"""
The seller's own "Reviews" panel (`/api/v1/seller/reviews/...`): every
review left on one of their own listings, and replying to one. See
apps.engagement.review_common for the shared read/reply serializers and
docs/seller/ for the panel this backs.
"""

from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.response import Response
from rest_framework import status

from apps.authentication.permissions import IsActiveVerifiedSellerActor
from apps.core.pagination import DefaultCursorPagination

from .filters import ReviewFilter
from .models import Review
from .review_common import CreateReplySerializer, ReviewReplySerializer, ReviewSerializer


class SellerReviewViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """List (cursor-paginated) and retrieve reviews on my own listings, and
    reply to one — see ReviewFilter for the filters, `search` for the
    listing's or the buyer's name."""

    permission_classes = [IsActiveVerifiedSellerActor]
    serializer_class = ReviewSerializer
    pagination_class = DefaultCursorPagination
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = ReviewFilter
    search_fields = ["listing__title", "listing__title_bn", "reviewer__name"]
    ordering_fields = ["created_at", "id"]
    ordering = ["-created_at", "-id"]

    def get_queryset(self):
        return (
            Review.objects.filter(listing__seller=self.request.user)
            .select_related("listing", "reviewer")
            .prefetch_related("replies")
        )

    @action(detail=True, methods=["post"], url_path="replies")
    def reply(self, request, pk=None):
        review = self.get_object()
        serializer = CreateReplySerializer(data=request.data, context={"request": request, "review": review})
        serializer.is_valid(raise_exception=True)
        reply = serializer.save()
        return Response(ReviewReplySerializer(reply).data, status=status.HTTP_201_CREATED)
