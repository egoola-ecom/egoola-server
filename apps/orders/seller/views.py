"""
The seller's own orders (`/api/v1/seller/orders/...`). See
docs/seller/seller-order-api-guide.md.
"""

from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.authentication.permissions import IsActiveVerifiedSellerActor
from apps.core.pagination import DefaultCursorPagination

from ..models import Order, Payment
from .filters import SellerOrderFilter, SellerPaymentFilter
from .serializers import (
    SellerOrderDetailSerializer,
    SellerOrderListSerializer,
    SellerOrderStatusSerializer,
    SellerPaymentDetailSerializer,
    SellerPaymentListSerializer,
    SellerPaymentStatusSerializer,
)


class SellerOrderViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.UpdateModelMixin, viewsets.GenericViewSet):
    """`GET /seller/orders/` (cursor-paginated) — product and gig orders
    placed with me. `GET /seller/orders/{id}/` — detail, with the buyer,
    every item, the payment and both status histories. `PATCH
    /seller/orders/{id}/` — move it forward: accept, reject (reason
    required), in_progress, shipped, delivered. The response is always the
    full detail shape, same as a GET."""

    permission_classes = [IsActiveVerifiedSellerActor]
    pagination_class = DefaultCursorPagination
    filterset_class = SellerOrderFilter
    search_fields = ["buyer__name", "buyer__phone", "buyer__email"]

    def get_queryset(self):
        qs = Order.objects.filter(
            seller=self.request.user, order_type__in=[Order.OrderType.PRODUCT, Order.OrderType.SERVICE],
        )
        if self.action == "retrieve":
            return qs.select_related(
                "buyer", "address", "address__country", "address__state", "address__city", "address__thana",
                "payment",
            ).prefetch_related(
                "items", "status_histories", "payment__status_histories", "payments__status_histories",
            )
        return qs.select_related("buyer")

    def get_serializer_class(self):
        if self.action in ("update", "partial_update"):
            return SellerOrderStatusSerializer
        if self.action == "retrieve":
            return SellerOrderDetailSerializer
        return SellerOrderListSerializer

    def update(self, request, *args, **kwargs):
        order = self.get_object()
        serializer = SellerOrderStatusSerializer(
            order, data=request.data, partial=kwargs.get("partial", False), context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        order = serializer.save()
        return Response(SellerOrderDetailSerializer(order).data)

    @action(detail=True, methods=["post"], url_path="payment-status")
    def payment_status(self, request, pk=None):
        """`POST /seller/orders/{id}/payment-status/` — `{"status": "paid"}`.
        Marks the order paid (e.g. cash collected outside the platform).
        See apps.orders.seller.serializers.SellerPaymentStatusSerializer."""
        order = self.get_object()
        serializer = SellerPaymentStatusSerializer(order, data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        try:
            serializer.save()  # returns the Payment, not the Order — `order` itself was updated in place
        except ValueError as exc:
            raise ValidationError(str(exc))
        return Response(SellerOrderDetailSerializer(order).data)


class SellerPaymentViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """`GET /seller/payments/` (cursor-paginated) — every payment on one of
    my orders, every attempt kept. `GET /seller/payments/{id}/` — detail,
    with the order it belongs to and its own full status history. List+
    retrieve only — a payment's status only ever changes through an order
    action (see SellerOrderViewSet.payment_status). See SellerPaymentFilter
    for the filters, `search` for the buyer's name/phone or the payment
    method."""

    permission_classes = [IsActiveVerifiedSellerActor]
    pagination_class = DefaultCursorPagination
    filterset_class = SellerPaymentFilter
    search_fields = ["gateway_txn_id", "method", "order__buyer__name", "order__buyer__phone"]

    def get_serializer_class(self):
        return SellerPaymentDetailSerializer if self.action == "retrieve" else SellerPaymentListSerializer

    def get_queryset(self):
        queryset = Payment.objects.filter(order__seller=self.request.user).select_related("order", "payment_gateway")
        if self.action == "retrieve":
            return queryset.select_related(
                "order__buyer", "order__address",
                "order__address__country", "order__address__state", "order__address__city", "order__address__thana",
            ).prefetch_related("order__items", "status_histories")
        return queryset
