import django_filters
from django.db.models import Exists, OuterRef

from apps.catalog.models import Listing
from apps.catalog.public.listings import buyer_visible_listings

from .models import Favourite, Review, ReviewReply


class ReviewFilter(django_filters.FilterSet):
    """Seller/admin "Reviews" panel filters.

    - `listing`: exact listing id (a product/gig detail page's own reviews).
    - `catalog_type`: product / service.
    - `has_reply`: true/false — whether this review has any reply yet
      (seller's or admin's).
    """

    catalog_type = django_filters.ChoiceFilter(field_name="listing__catalog_type", choices=Listing.CatalogType.choices)
    has_reply = django_filters.BooleanFilter(method="filter_has_reply")

    class Meta:
        model = Review
        fields = ["listing"]

    def filter_has_reply(self, queryset, name, value):
        has_reply = Exists(ReviewReply.objects.filter(review=OuterRef("pk")))
        return queryset.filter(has_reply) if value else queryset.exclude(has_reply)


class FavouriteFilter(django_filters.FilterSet):
    """Admin wishlist list filters.

    - `buyer`: exact buyer id.
    - `listing`: exact listing id.
    - `catalog_type`: product / service (of the saved listing).
    - `listing_visible`: true/false — whether the saved listing currently
      passes the buyer-facing visibility rule (approved, seller verified and
      active). Admin sees every favourite either way; this only narrows it.
    - `created_from` / `created_to`: inclusive dates (YYYY-MM-DD).
    """

    catalog_type = django_filters.ChoiceFilter(field_name="listing__catalog_type", choices=Listing.CatalogType.choices)
    listing_visible = django_filters.BooleanFilter(method="filter_listing_visible")
    created_from = django_filters.DateFilter(field_name="created_at", lookup_expr="date__gte")
    created_to = django_filters.DateFilter(field_name="created_at", lookup_expr="date__lte")

    class Meta:
        model = Favourite
        fields = ["buyer", "listing"]

    def filter_listing_visible(self, queryset, name, value):
        visible = Exists(buyer_visible_listings().filter(pk=OuterRef("listing_id")))
        return queryset.filter(visible) if value else queryset.exclude(visible)
