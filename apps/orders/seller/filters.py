import django_filters

from ..models import Order, Payment


class SellerOrderFilter(django_filters.FilterSet):
    """A seller's own order list filters: `status`/`order_type` exact,
    `created_from`/`created_to` inclusive dates (YYYY-MM-DD)."""

    created_from = django_filters.DateFilter(field_name="created_at", lookup_expr="date__gte")
    created_to = django_filters.DateFilter(field_name="created_at", lookup_expr="date__lte")

    class Meta:
        model = Order
        fields = ["status", "order_type"]


class SellerPaymentFilter(django_filters.FilterSet):
    """A seller's own payment list filters: `order`, `status`, `purpose`,
    `gateway_slug` exact, plus a created_from/created_to date range. Always
    scoped to the seller's own payments first (see SellerPaymentViewSet) —
    nothing here lets a filter reach into another seller's."""

    created_from = django_filters.DateFilter(field_name="created_at", lookup_expr="date__gte")
    created_to = django_filters.DateFilter(field_name="created_at", lookup_expr="date__lte")

    class Meta:
        model = Payment
        fields = ["order", "status", "purpose", "gateway_slug"]
