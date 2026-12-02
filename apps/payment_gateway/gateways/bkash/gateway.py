"""
bKash Tokenized Checkout (one-time payment only — no saved-agreement/
recurring flow, see the Phase 9b plan). Flow:

1. checkout -> `initiate()` -> POST .../checkout/create -> a `bkashURL` the
   buyer's browser is sent to (bKash's own hosted payment page).
2. bKash redirects the browser back to our own callback URL (a GET with
   `paymentID`/`status` query params — not a server-to-server webhook) —
   see apps.payment_gateway.gateways.bkash.views.BkashCallbackView.
3. That view calls `execute()` here to finalize the payment server-side,
   which is what actually moves money / returns the authoritative result.
   A timeout or an ambiguous status code from bKash falls back to `query()`
   instead of guessing — bKash's own guidance, and what the reference
   payment-service implementation does too.

Auth: `grant token` is cached (Django's cache framework — whatever backend
is configured; swapping in Redis later needs no code change here) since
bKash's token is valid for its own `expires_in` and re-granting on every
call is both slower and against bKash's own rate-limit guidance.
"""

import logging
import secrets

import requests
from django.conf import settings
from django.core.cache import cache
from apps.orders.models import Payment

from .. import register
from ..base import GatewayCallbackResult, GatewayConfigError, GatewayInitiateResult, PaymentGatewayStrategy
from .endpoints import BkashEndpoint, callback_url

logger = logging.getLogger(__name__)

TOKEN_CACHE_KEY = "bkash_id_token"
TIMEOUT = 30
# bKash's own "ambiguous, go query instead" status codes (execute/create can
# return these when the result isn't yet certain) — see bKash's Tokenized
# Checkout integration guide.
AMBIGUOUS_STATUS_CODES = {"2062", "2117"}
REQUIRED_SETTINGS = ("BKASH_APP_KEY", "BKASH_APP_SECRET", "BKASH_USERNAME", "BKASH_PASSWORD")


@register
class BkashGateway(PaymentGatewayStrategy):
    slug = "bkash"

    # --- credentials / auth --------------------------------------------

    def _credentials(self):
        missing = [name for name in REQUIRED_SETTINGS if not getattr(settings, name, None)]
        if missing:
            raise GatewayConfigError(f"bKash is not configured: missing {', '.join(missing)}.")
        return {name: getattr(settings, name) for name in REQUIRED_SETTINGS}

    def _grant_token(self, creds):
        resp = requests.post(
            f"{settings.BKASH_PAYMENT_URL}{BkashEndpoint.GRANT_TOKEN.value}",
            json={"app_key": creds["BKASH_APP_KEY"], "app_secret": creds["BKASH_APP_SECRET"]},
            headers={
                "username": creds["BKASH_USERNAME"], "password": creds["BKASH_PASSWORD"],
                "Content-Type": "application/json", "Accept": "application/json",
            },
            timeout=TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()
        if not data.get("id_token"):
            raise GatewayConfigError(f"bKash token grant did not return an id_token: {data}")
        # A minute of slack before the real expiry, so a borderline-stale
        # cached token is never handed to a call that then gets a 401.
        cache.set(TOKEN_CACHE_KEY, data["id_token"], timeout=max(int(data.get("expires_in", 3600)) - 60, 60))
        return data["id_token"]

    def _headers(self, creds):
        token = cache.get(TOKEN_CACHE_KEY) or self._grant_token(creds)
        return {
            "Content-Type": "application/json", "Accept": "application/json",
            "Authorization": token, "X-App-Key": creds["BKASH_APP_KEY"],
        }

    def _post(self, path, body, creds):
        """One retry on a 401 (cached token went stale between the cache
        check and bKash seeing it) — re-grants once, then gives up."""
        headers = self._headers(creds)
        resp = requests.post(f"{settings.BKASH_PAYMENT_URL}{path}", json=body, headers=headers, timeout=TIMEOUT)
        if resp.status_code == 401:
            cache.delete(TOKEN_CACHE_KEY)
            headers = self._headers(creds)
            resp = requests.post(f"{settings.BKASH_PAYMENT_URL}{path}", json=body, headers=headers, timeout=TIMEOUT)
        resp.raise_for_status()
        return resp.json()

    # --- checkout ---------------------------------------------------------

    def initiate(self, payment) -> GatewayInitiateResult:
        creds = self._credentials()
        data = self._post(
            BkashEndpoint.CREATE_PAYMENT.value,
            {
                "mode": "0011",
                # The buyer's own uuid, not their integer id — bKash (and its
                # own logs/dashboard) never needs to see our sequential ids.
                "payerReference": str(payment.order.buyer.uuid),
                "callbackURL": callback_url(),
                "amount": str(payment.amount),
                "currency": "BDT",
                "intent": "sale",
                # bKash requires this unique per attempt — a retry (see
                # apps.orders.services.retry_gateway_payment) reuses the
                # same payment row but must mint a new invoice number, so
                # this includes a short random suffix rather than just
                # order/payment id.
                "merchantInvoiceNumber": f"EG-{payment.order_id}-{payment.id}-{_short_token()}",
            },
            creds,
        )
        if not data.get("bkashURL") or not data.get("paymentID"):
            raise GatewayConfigError(f"bKash create did not return a checkout URL: {data}")
        return GatewayInitiateResult(redirect_url=data["bkashURL"], gateway_txn_id=data["paymentID"], raw_response=data)

    # --- callback (called by apps.payment_gateway.gateways.bkash.views.BkashCallbackView) --

    def extract_payment_id(self, query_params) -> str | None:
        return query_params.get("paymentID")

    def execute(self, payment, query_params) -> GatewayCallbackResult:
        """bKash's redirect itself already carries a status — `cancel`/
        `failure` never reached a chargeable state at all, so there's
        nothing to execute; only `success` needs the execute call to
        actually finalize (and get) the charge."""
        status_param = (query_params.get("status") or "").lower()
        if status_param != "success":
            mapped = Payment.Status.CANCELLED if status_param == "cancel" else Payment.Status.FAILED
            return GatewayCallbackResult(status=mapped, gateway_txn_id=payment.gateway_txn_id, raw_response=dict(query_params))

        payment_id = query_params.get("paymentID") or payment.gateway_txn_id
        creds = self._credentials()
        try:
            data = self._post(BkashEndpoint.EXECUTE_PAYMENT.value, {"paymentID": payment_id}, creds)
        except requests.Timeout:
            logger.warning("bKash execute timed out for payment %s — falling back to query", payment.id)
            return self.query(payment)

        if data.get("transactionStatus") == "Completed":
            return GatewayCallbackResult(status=Payment.Status.PAID, gateway_txn_id=data.get("trxID") or payment_id, raw_response=data)
        if data.get("statusCode") in AMBIGUOUS_STATUS_CODES:
            return self.query(payment)
        return GatewayCallbackResult(status=Payment.Status.FAILED, gateway_txn_id=payment_id, raw_response=data)

    def query(self, payment) -> GatewayCallbackResult:
        """Authoritative status check, independent of execute — used as a
        fallback when execute's own result was ambiguous or timed out."""
        creds = self._credentials()
        data = self._post(BkashEndpoint.QUERY_PAYMENT.value, {"paymentID": payment.gateway_txn_id}, creds)
        if data.get("transactionStatus") == "Completed":
            return GatewayCallbackResult(
                status=Payment.Status.PAID, gateway_txn_id=data.get("trxID") or payment.gateway_txn_id, raw_response=data,
            )
        return GatewayCallbackResult(status=Payment.Status.FAILED, gateway_txn_id=payment.gateway_txn_id, raw_response=data)


def _short_token():
    return secrets.token_hex(4)
