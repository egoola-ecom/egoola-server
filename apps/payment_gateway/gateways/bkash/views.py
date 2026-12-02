"""
bKash's own callback — everything about bKash lives in this sub-package
(gateway.py, this file, urls.py), so a future gateway is a self-contained
sibling folder, not scattered edits across the app.
"""

import logging

from django.conf import settings
from django.http import HttpResponseRedirect
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from apps.orders.models import Payment
from apps.orders.services import apply_gateway_callback_result

from .. import get_strategy
from ..base import GatewayConfigError

logger = logging.getLogger(__name__)


class BkashCallbackView(APIView):
    """`GET /api/v1/public/payment-gateway/bkash/callback/` — bKash redirects
    the buyer's browser here (not a server-to-server webhook), with
    `paymentID`/`status` query params. No auth: this request carries no
    buyer session, only the `paymentID` bKash itself handed back from
    `initiate()` — that's the only thing that ties it back to one of our
    Payment rows."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        gateway = get_strategy("bkash")
        payment_id = gateway.extract_payment_id(request.query_params)
        payment = (
            Payment.objects.select_related("order").filter(gateway_slug="bkash", gateway_txn_id=payment_id).first()
            if payment_id else None
        )
        if payment is None:
            logger.warning("bKash callback for an unknown paymentID: %s", payment_id)
            return HttpResponseRedirect(f"{settings.FRONTEND_BASE_URL}/buyer/orders?payment=not_found")

        try:
            result = gateway.execute(payment, request.query_params)
        except GatewayConfigError:
            logger.exception("bKash misconfigured while handling callback for payment %s", payment.id)
            return HttpResponseRedirect(f"{settings.FRONTEND_BASE_URL}/buyer/orders/{payment.order_id}?payment=error")

        apply_gateway_callback_result(payment, result)
        flag = "success" if result.status == Payment.Status.PAID else "failed"
        return HttpResponseRedirect(f"{settings.FRONTEND_BASE_URL}/buyer/orders/{payment.order_id}?payment={flag}")
