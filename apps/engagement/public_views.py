"""
Public, read-only reviews for a listing's product/gig detail page
(`GET /api/v1/public/engagement/reviews/?listing=<id>`). No login. See
apps.engagement.buyer_views for how a review gets created.
"""

from rest_framework import mixins, viewsets
from rest_framework.permissions import AllowAny

from apps.core.pagination import DefaultCursorPagination

from .models import Review
from .review_common import ReviewSerializer


class PublicReviewViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = ReviewSerializer
    pagination_class = DefaultCursorPagination
    filterset_fields = ["listing"]

    def get_queryset(self):
        return (
            Review.objects.select_related("listing")
            .prefetch_related("replies")
            .all()
        )
