"""
Reviews & Favourites (DB Redesign doc, Section 3.10).

`Review` ties back to a specific completed `Order` (not a bare listing id),
making an uncompleted-order review structurally awkward to create by
accident. `Favourite` drops the five mutually-exclusive legacy shop-id
columns in favor of one `listing`. Replaces reviews, favourits.
"""

from django.db import models

from apps.core.models import AuditedModel


class Review(AuditedModel):
    """A buyer's write-once review of one listing from one completed order.
    No rating yet (see the Planning doc — rating is a separate, later
    piece of work); `content` alone is the review for now."""

    order = models.ForeignKey(
        "orders.Order", on_delete=models.CASCADE, related_name="reviews", db_column="orderId"
    )
    reviewer = models.ForeignKey(
        "accounts.User", on_delete=models.CASCADE, related_name="reviews", db_column="reviewerId"
    )
    # Denormalized alongside order for fast "all reviews for this listing" queries.
    listing = models.ForeignKey(
        "catalog.Listing", on_delete=models.CASCADE, related_name="reviews", db_column="listingId"
    )
    content = models.TextField()

    class Meta:
        db_table = "reviews"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["order", "listing"], name="unique_review_per_order_per_listing"),
        ]

    def __str__(self):
        return f"Review #{self.pk}"


class ReviewReply(AuditedModel):
    """A reply to a `Review` — from the listing's seller or from an admin
    (`creator_type`/`created_by`/`creator_name`, inherited from
    AuditedModel, *are* the reply's author; no separate actor fields).

    `parent` is a self-reference reserved for a future deeper reply tree
    (a reply to a reply); for now every reply's `parent` is enforced null
    at the API layer — only review -> reply (depth 1) is allowed."""

    review = models.ForeignKey(Review, on_delete=models.CASCADE, related_name="replies", db_column="reviewId")
    parent = models.ForeignKey(
        "self", on_delete=models.CASCADE, null=True, blank=True, related_name="children", db_column="parentId"
    )
    content = models.TextField()

    class Meta:
        db_table = "reviewReplies"
        ordering = ["created_at"]

    def __str__(self):
        return f"ReviewReply #{self.pk}"


class Favourite(AuditedModel):
    buyer = models.ForeignKey(
        "accounts.User", on_delete=models.CASCADE, related_name="favourites", db_column="buyerId"
    )
    listing = models.ForeignKey(
        "catalog.Listing", on_delete=models.CASCADE, related_name="favourited_by", db_column="listingId"
    )

    class Meta:
        db_table = "favourites"
        constraints = [
            models.UniqueConstraint(fields=["buyer", "listing"], name="unique_favourite_per_buyer_per_listing"),
        ]

    def __str__(self):
        return f"Favourite: buyer {self.buyer_id} / listing {self.listing_id}"
