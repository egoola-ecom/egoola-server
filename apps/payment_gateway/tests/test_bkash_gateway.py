"""
bKash gateway — unit tests against mocked HTTP (no real sandbox credentials
needed; `requests.post` is patched). Covers the parts a live-server smoke
script can't exercise without real bKash credentials: initiate/execute/query
mapping, the config-missing path, the callback's idempotency, and retry.

This is the first Django TestCase in the repo — everything else is a
live-server smoke script (scripts/smoke/) — because mocking a third-party
gateway's HTTP responses is the one thing that genuinely needs it; the repo's
own live-server pattern can't fake what bKash's sandbox would say without
real credentials. See scripts/smoke/README.md for the live-server convention
this complements rather than replaces.
"""

import json
from decimal import Decimal
from unittest.mock import patch

import requests
from django.core.cache import cache
from django.test import TestCase, override_settings

from apps.accounts.models import Seller, User
from apps.core.models import ActorType
from apps.payment_gateway.gateways.bkash.gateway import TOKEN_CACHE_KEY, BkashGateway
from apps.payment_gateway.gateways.base import GatewayConfigError
from apps.orders.models import Cart, Order, Payment, PaymentGateway
from apps.orders.services import apply_gateway_callback_result, initiate_gateway_payment, pay_order

BKASH_SETTINGS = dict(
    BKASH_PAYMENT_URL="https://tokenized.sandbox.bka.sh/v1.2.0-beta",
    BKASH_APP_KEY="test-app-key",
    BKASH_APP_SECRET="test-app-secret",
    BKASH_USERNAME="test-username",
    BKASH_PASSWORD="test-password",
)

TOKEN_GRANT_RESPONSE = {"id_token": "fake-id-token", "expires_in": 3600}
CREATE_RESPONSE = {"bkashURL": "https://sandbox.bka.sh/checkout/abc", "paymentID": "TR0001"}
EXECUTE_SUCCESS = {
    "transactionStatus": "Completed", "amount": "100.00", "merchantInvoiceNumber": "EG-1-1-abcd1234",
    "paymentID": "TR0001", "trxID": "8A2B3C", "paymentExecuteTime": "2026-01-01T00:00:00", "agreementID": None,
    "customerMsisdn": "01700000000",
}
EXECUTE_AMBIGUOUS = {"statusCode": "2062", "statusMessage": "Ambiguous"}
QUERY_SUCCESS = {"transactionStatus": "Completed", "trxID": "8A2B3C"}


class BkashGatewayTests(TestCase):
    def setUp(self):
        cache.delete(TOKEN_CACHE_KEY)
        self.gateway = BkashGateway()
        self.buyer = User.objects.create(name="Test Buyer", phone="01800000001", password="x")
        self.buyer.actor_type = ActorType.USER  # set by ActorJWTAuthentication in real requests
        self.seller = Seller.objects.create(name="Test Seller", email="seller@example.com", phone="01800000002", password="x")
        self.payment_gateway = PaymentGateway.objects.create(name="bKash", slug="bkash", is_active=True)
        self.order = Order.objects.create(
            buyer=self.buyer, seller=self.seller, order_type=Order.OrderType.PRODUCT,
            subtotal=Decimal("100.00"), total=Decimal("100.00"), payable=Decimal("100.00"),
            payment_gateway=self.payment_gateway, gateway_slug="bkash", payment_status=Payment.Status.DUE,
        )
        self.payment = Payment.objects.create(
            order=self.order, user_id=self.buyer.id, user_type=Payment.UserType.USER, seller=self.seller,
            purpose=Payment.Purpose.CHECKOUT_PAYMENT, direction=Payment.Direction.DEBIT,
            amount=Decimal("100.00"), method="bKash", payment_gateway=self.payment_gateway, gateway_slug="bkash",
            status=Payment.Status.DUE,
        )
        self.order.payment = self.payment
        self.order.save(update_fields=["payment"])

    def tearDown(self):
        cache.delete(TOKEN_CACHE_KEY)

    # --- config ---------------------------------------------------------

    def test_initiate_without_config_raises(self):
        with self.assertRaises(GatewayConfigError):
            self.gateway.initiate(self.payment)

    # --- initiate ---------------------------------------------------------

    @override_settings(**BKASH_SETTINGS)
    @patch("apps.payment_gateway.gateways.bkash.gateway.requests.post")
    def test_initiate_success(self, mock_post):
        mock_post.side_effect = [_response(TOKEN_GRANT_RESPONSE), _response(CREATE_RESPONSE)]
        result = self.gateway.initiate(self.payment)
        self.assertEqual(result.redirect_url, CREATE_RESPONSE["bkashURL"])
        self.assertEqual(result.gateway_txn_id, "TR0001")
        self.assertEqual(mock_post.call_count, 2)
        self.assertEqual(cache.get(TOKEN_CACHE_KEY), "fake-id-token")

    @override_settings(**BKASH_SETTINGS)
    @patch("apps.payment_gateway.gateways.bkash.gateway.requests.post")
    def test_initiate_reuses_cached_token(self, mock_post):
        cache.set(TOKEN_CACHE_KEY, "already-cached-token", timeout=3600)
        mock_post.side_effect = [_response(CREATE_RESPONSE)]
        result = self.gateway.initiate(self.payment)
        self.assertEqual(result.gateway_txn_id, "TR0001")
        mock_post.assert_called_once()  # no token-grant call — the cache was used

    @override_settings(**BKASH_SETTINGS)
    @patch("apps.payment_gateway.gateways.bkash.gateway.requests.post")
    def test_initiate_gateway_payment_service_moves_status_to_initiated(self, mock_post):
        mock_post.side_effect = [_response(TOKEN_GRANT_RESPONSE), _response(CREATE_RESPONSE)]
        redirect_url = initiate_gateway_payment(self.payment)
        self.payment.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(redirect_url, CREATE_RESPONSE["bkashURL"])
        self.assertEqual(self.payment.status, Payment.Status.INITIATED)
        self.assertEqual(self.payment.gateway_txn_id, "TR0001")
        self.assertEqual(self.order.payment_status, Payment.Status.INITIATED)

    def test_initiate_gateway_payment_is_noop_for_cash_on_delivery(self):
        cod, _ = PaymentGateway.objects.get_or_create(slug="cash-on-delivery", defaults={"name": "Cash on Delivery", "is_active": True})
        self.payment.payment_gateway, self.payment.gateway_slug = cod, "cash-on-delivery"
        self.payment.save()
        self.assertIsNone(initiate_gateway_payment(self.payment))
        self.payment.refresh_from_db()
        self.assertEqual(self.payment.status, Payment.Status.DUE)

    # --- execute / callback ------------------------------------------------

    @override_settings(**BKASH_SETTINGS)
    @patch("apps.payment_gateway.gateways.bkash.gateway.requests.post")
    def test_execute_success_marks_paid(self, mock_post):
        self.payment.status, self.payment.gateway_txn_id = Payment.Status.INITIATED, "TR0001"
        self.payment.save()
        mock_post.side_effect = [_response(TOKEN_GRANT_RESPONSE), _response(EXECUTE_SUCCESS)]

        result = self.gateway.execute(self.payment, {"paymentID": "TR0001", "status": "success"})
        apply_gateway_callback_result(self.payment, result)

        self.payment.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(self.payment.status, Payment.Status.PAID)
        self.assertEqual(self.payment.gateway_txn_id, "8A2B3C")
        self.assertEqual(self.order.payment_status, Payment.Status.PAID)
        # Payment success never auto-advances the order's own fulfilment status.
        self.assertEqual(self.order.status, Order.Status.PENDING)

    def test_execute_cancel_status_maps_to_cancelled_with_no_api_call(self):
        self.payment.status, self.payment.gateway_txn_id = Payment.Status.INITIATED, "TR0001"
        self.payment.save()
        with patch("apps.payment_gateway.gateways.bkash.gateway.requests.post") as mock_post:
            result = self.gateway.execute(self.payment, {"paymentID": "TR0001", "status": "cancel"})
            mock_post.assert_not_called()
        self.assertEqual(result.status, Payment.Status.CANCELLED)

        apply_gateway_callback_result(self.payment, result)
        self.payment.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(self.payment.status, Payment.Status.CANCELLED)
        # Order stays pending — the buyer can retry, nothing auto-cancels it.
        self.assertEqual(self.order.status, Order.Status.PENDING)

    @override_settings(**BKASH_SETTINGS)
    @patch("apps.payment_gateway.gateways.bkash.gateway.requests.post")
    def test_execute_ambiguous_status_falls_back_to_query(self, mock_post):
        self.payment.status, self.payment.gateway_txn_id = Payment.Status.INITIATED, "TR0001"
        self.payment.save()
        mock_post.side_effect = [_response(TOKEN_GRANT_RESPONSE), _response(EXECUTE_AMBIGUOUS), _response(QUERY_SUCCESS)]
        result = self.gateway.execute(self.payment, {"paymentID": "TR0001", "status": "success"})
        self.assertEqual(result.status, Payment.Status.PAID)
        self.assertEqual(mock_post.call_count, 3)

    @override_settings(**BKASH_SETTINGS)
    @patch("apps.payment_gateway.gateways.bkash.gateway.requests.post")
    def test_execute_timeout_falls_back_to_query(self, mock_post):
        self.payment.status, self.payment.gateway_txn_id = Payment.Status.INITIATED, "TR0001"
        self.payment.save()
        mock_post.side_effect = [_response(TOKEN_GRANT_RESPONSE), requests.Timeout(), _response(QUERY_SUCCESS)]
        result = self.gateway.execute(self.payment, {"paymentID": "TR0001", "status": "success"})
        self.assertEqual(result.status, Payment.Status.PAID)

    def test_apply_callback_result_is_idempotent(self):
        self.payment.status = Payment.Status.PAID
        self.payment.save()
        from apps.payment_gateway.gateways.base import GatewayCallbackResult

        apply_gateway_callback_result(self.payment, GatewayCallbackResult(status=Payment.Status.FAILED, gateway_txn_id="x"))
        self.payment.refresh_from_db()
        self.assertEqual(self.payment.status, Payment.Status.PAID)  # unchanged — already settled

    # --- pay_order ("Pay now" / switch gateway) -----------------------------

    def _make_cart(self):
        return Cart.objects.create(
            buyer=self.buyer, seller=self.seller, cart_type=Cart.CatalogType.PRODUCT, is_active=True,
            order=self.order, created_by=self.buyer.id, creator_type=self.buyer.actor_type, creator_name=self.buyer.name,
        )

    @override_settings(**BKASH_SETTINGS)
    @patch("apps.payment_gateway.gateways.bkash.gateway.requests.post")
    def test_pay_order_after_cancel_creates_a_new_payment_row(self, mock_post):
        self.payment.status, self.payment.gateway_txn_id = Payment.Status.CANCELLED, "TR0001"
        self.payment.save()
        self.order.payment_status = Payment.Status.CANCELLED
        self.order.save(update_fields=["payment_status"])
        mock_post.side_effect = [_response(TOKEN_GRANT_RESPONSE), _response({**CREATE_RESPONSE, "paymentID": "TR0002"})]

        redirect_url = pay_order(self.order, self.payment_gateway, self.buyer)

        self.order.refresh_from_db()
        self.assertEqual(redirect_url, CREATE_RESPONSE["bkashURL"])
        self.assertEqual(self.order.payments.count(), 2)  # the old failed one, plus this new attempt
        new_payment = self.order.payments.exclude(pk=self.payment.pk).get()
        self.assertEqual(new_payment.status, Payment.Status.INITIATED)
        self.assertEqual(new_payment.gateway_txn_id, "TR0002")
        self.assertEqual(self.order.payment_id, new_payment.id)  # "current payment" repoints to the new attempt
        # The old (failed) payment is untouched — its own history stays intact.
        self.payment.refresh_from_db()
        self.assertEqual(self.payment.status, Payment.Status.CANCELLED)

    def test_pay_order_switching_to_cod_deactivates_the_cart_immediately(self):
        cart = self._make_cart()
        self.payment.status = Payment.Status.FAILED
        self.payment.save()
        self.order.payment_status = Payment.Status.FAILED
        self.order.save(update_fields=["payment_status"])
        cod, _ = PaymentGateway.objects.get_or_create(slug="cash-on-delivery", defaults={"name": "Cash on Delivery", "is_active": True})

        redirect_url = pay_order(self.order, cod, self.buyer)

        self.assertIsNone(redirect_url)  # COD needs no off-site redirect
        self.order.refresh_from_db()
        cart.refresh_from_db()
        self.assertEqual(self.order.gateway_slug, "cash-on-delivery")
        self.assertEqual(self.order.payment.status, Payment.Status.DUE)
        self.assertFalse(cart.is_active)  # settled method, nothing left to confirm — spend the cart now

    @override_settings(**BKASH_SETTINGS)
    @patch("apps.payment_gateway.gateways.bkash.gateway.requests.post")
    def test_pay_order_bkash_attempt_leaves_cart_active_until_confirmed(self, mock_post):
        cart = self._make_cart()
        self.payment.status = Payment.Status.FAILED
        self.payment.save()
        self.order.payment_status = Payment.Status.FAILED
        self.order.save(update_fields=["payment_status"])
        mock_post.side_effect = [_response(TOKEN_GRANT_RESPONSE), _response({**CREATE_RESPONSE, "paymentID": "TR0003"})]

        pay_order(self.order, self.payment_gateway, self.buyer)

        cart.refresh_from_db()
        self.assertTrue(cart.is_active)  # still unconfirmed — only a callback's PAID result spends it

    def test_pay_order_refuses_an_already_paid_order(self):
        self.payment.status = Payment.Status.PAID
        self.payment.save()
        self.order.payment_status = Payment.Status.PAID
        self.order.save(update_fields=["payment_status"])
        with self.assertRaises(ValueError):
            pay_order(self.order, self.payment_gateway, self.buyer)

    def test_pay_order_refuses_a_cancelled_order(self):
        self.order.status = Order.Status.CANCELLED
        self.order.save(update_fields=["status"])
        with self.assertRaises(ValueError):
            pay_order(self.order, self.payment_gateway, self.buyer)

    def test_apply_gateway_callback_result_paid_deactivates_the_cart(self):
        from apps.payment_gateway.gateways.base import GatewayCallbackResult

        cart = self._make_cart()
        self.payment.status = Payment.Status.INITIATED
        self.payment.save()

        apply_gateway_callback_result(
            self.payment, GatewayCallbackResult(status=Payment.Status.PAID, gateway_txn_id="8A2B3C"),
        )

        cart.refresh_from_db()
        self.assertFalse(cart.is_active)


def _response(json_body, status_code=200):
    resp = requests.Response()
    resp.status_code = status_code
    resp._content = json.dumps(json_body).encode()
    return resp
