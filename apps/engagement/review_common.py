"""
Shared read serializers for reviews, used as-is by the public, buyer,
seller and admin review endpoints (only the write side differs per role —
see buyer_serializers.py for creating one, and seller_serializers.py /
serializers.py for replying to one).
"""

from rest_framework import serializers

from .models import Review, ReviewReply


class ReviewReplySerializer(serializers.ModelSerializer):
    """`creator_type`/`creator_name` (from AuditedModel) *are* who replied —
    "seller" or "admin" — there is no separate actor field."""

    class Meta:
        model = ReviewReply
        fields = ["id", "parent", "content", "creator_type", "creator_name", "created_at"]


class CreateReplySerializer(serializers.Serializer):
    """A seller or admin reply to one `Review` — `review` comes from the
    view's context, never the client. `parent` is never accepted here: every
    reply this endpoint makes is a direct (depth 1) child of the review
    itself; a reply-to-a-reply is not offered yet (see ReviewReply)."""

    content = serializers.CharField()

    def create(self, validated_data):
        actor = self.context["request"].user
        review = self.context["review"]
        return ReviewReply.objects.create(
            review=review,
            content=validated_data["content"],
            created_by=actor.id,
            creator_type=actor.actor_type,
            creator_name=actor.name,
        )


class ReviewSerializer(serializers.ModelSerializer):
    """A review with its direct replies nested under it — depth 1 only for
    now (see ReviewReply)."""

    reviewer_name = serializers.CharField(source="reviewer.name", read_only=True)
    listing_title = serializers.CharField(source="listing.title", read_only=True)
    listing_catalog_type = serializers.CharField(source="listing.catalog_type", read_only=True)
    replies = ReviewReplySerializer(many=True, read_only=True)

    class Meta:
        model = Review
        fields = [
            "id", "order", "listing", "listing_title", "listing_catalog_type",
            "reviewer", "reviewer_name", "content", "replies", "created_at",
        ]
        read_only_fields = fields
