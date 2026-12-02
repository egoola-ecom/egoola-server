import django_filters
from django.db.models import Exists, OuterRef

from ..models import Cart, CartItem, Order, Payment


class CartFilter(django_filters.FilterSet):
    """Admin cart list filters.

    - `buyer`: exact buyer id.
    - `seller`: exact seller id (a cart never spans sellers — see the Cart
      model docstring — so this finds all of one seller's carts directly;
      use `0` for admin-owned-listing carts, which have no seller).
    - `cart_type`, `is_active`: exact.
    - `has_order`: true/false — whether this cart has already become an order.
    - `listing`: only carts that hold this listing id (any line).
    - `created_from` / `created_to`: inclusive dates (YYYY-MM-DD).
    """

    seller = django_filters.NumberFilter(method="filter_seller")
    has_order = django_filters.BooleanFilter(field_name="order", lookup_expr="isnull", exclude=True)
    listing = django_filters.NumberFilter(method="filter_listing")
    created_from = django_filters.DateFilter(field_name="created_at", lookup_expr="date__gte")
    created_to = django_filters.DateFilter(field_name="created_at", lookup_expr="date__lte")

    class Meta:
        model = Cart
        fields = ["buyer", "cart_type", "is_active"]

    def filter_seller(self, queryset, name, value):
        return queryset.filter(seller_id=value if value else None)

    def filter_listing(self, queryset, name, value):
        return queryset.filter(Exists(CartItem.objects.filter(cart=OuterRef("pk"), listing_id=value)))


class AdminOrderFilter(django_filters.FilterSet):
    """Admin order list filters: `buyer`, `seller`, `status`, `order_type`
    exact, plus a created_from/created_to date range."""

    created_from = django_filters.DateFilter(field_name="created_at", lookup_expr="date__gte")
    created_to = django_filters.DateFilter(field_name="created_at", lookup_expr="date__lte")

    class Meta:
        model = Order
        fields = ["buyer", "seller", "status", "order_type"]


class AdminPaymentFilter(django_filters.FilterSet):
    """Admin payment list filters.

    - `order`, `seller`, `status`, `purpose`, `gateway_slug`: exact.
    - `payment_gateway`: exact gateway id (the live FK — see `gateway_slug`
      for the gateway as it was at payment time, which survives a rename).
    - `created_from` / `created_to`: inclusive dates (YYYY-MM-DD).
    """

    created_from = django_filters.DateFilter(field_name="created_at", lookup_expr="date__gte")
    created_to = django_filters.DateFilter(field_name="created_at", lookup_expr="date__lte")

    class Meta:
        model = Payment
        fields = ["order", "seller", "status", "purpose", "payment_gateway", "gateway_slug"]
