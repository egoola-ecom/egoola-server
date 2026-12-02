"""
Serializers for the buyer's own wishlist (`/api/v1/buyer/favourites/...`).
See buyer_views.py and docs/buyer/buyer-api-guide.md.
"""

from rest_framework import serializers

from apps.catalog.models import Listing
from apps.catalog.public.listings import PublicGigListSerializer, PublicProductListSerializer, buyer_visible_listings
from apps.orders.models import Order

from .models import Favourite, Review


class FavouriteSerializer(serializers.ModelSerializer):
    """The saved listing, shown exactly as it appears while browsing (same
    row shape as the public product/gig lists) — a product or a gig picks
    its own serializer by `catalog_type`, since the two show different
    fields (price range vs. price-per-unit)."""

    catalog_type = serializers.CharField(source="listing.catalog_type", read_only=True)
    listing = serializers.SerializerMethodField()

    class Meta:
        model = Favourite
        fields = ["id", "catalog_type", "listing", "created_at"]

    def get_listing(self, obj):
        is_product = obj.listing.catalog_type == Listing.CatalogType.PRODUCT
        serializer_class = PublicProductListSerializer if is_product else PublicGigListSerializer
        return serializer_class(obj.listing, context=self.context).data


class AddFavouriteSerializer(serializers.Serializer):
    listing = serializers.PrimaryKeyRelatedField(queryset=buyer_visible_listings())


class CreateReviewSerializer(serializers.Serializer):
    """Write-once: an order's buyer may review a listing that order actually
    contains, only once that order is delivered or completed, and only once
    per (order, listing) — the DB also enforces that last one."""

    order = serializers.PrimaryKeyRelatedField(queryset=Order.objects.all())
    listing = serializers.PrimaryKeyRelatedField(queryset=Listing.objects.all())
    content = serializers.CharField()

    def validate(self, attrs):
        request = self.context["request"]
        order, listing = attrs["order"], attrs["listing"]
        if order.buyer_id != request.user.id:
            raise serializers.ValidationError({"order": "Not your order."})
        if order.status not in (Order.Status.DELIVERED, Order.Status.COMPLETED):
            raise serializers.ValidationError({"order": "You can only review a delivered or completed order."})
        in_order = order.listing_id == listing.id or order.items.filter(listing_id=listing.id).exists()
        if not in_order:
            raise serializers.ValidationError({"listing": "This listing is not part of that order."})
        if Review.objects.filter(order=order, listing=listing).exists():
            raise serializers.ValidationError({"listing": "You already reviewed this listing for this order."})
        return attrs

    def create(self, validated_data):
        actor = self.context["request"].user
        return Review.objects.create(
            order=validated_data["order"],
            listing=validated_data["listing"],
            content=validated_data["content"],
            reviewer=actor,
            created_by=actor.id,
            creator_type=actor.actor_type,
            creator_name=actor.name,
        )
