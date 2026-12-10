"""Seller Guide: bilingual, step-by-step seller help, backed entirely by
content.GUIDES (no DB). See apps.seller_guide.content for the content and
block schema."""

from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authentication.permissions import IsSellerActor

from .content import GUIDES, GUIDES_BY_SLUG
from .serializers import GuideSummarySerializer


class GuideListView(APIView):
    permission_classes = [IsSellerActor]

    def get(self, request):
        rows = sorted(GUIDES, key=lambda guide: guide["order"])
        data = GuideSummarySerializer(rows, many=True).data
        return Response(data)


class GuideDetailView(APIView):
    permission_classes = [IsSellerActor]

    def get(self, request, slug):
        guide = GUIDES_BY_SLUG.get(slug)
        if guide is None:
            raise NotFound("No guide matches the given slug.")

        # `sections`/`blocks` are our own authored, fixed-shape content (see
        # content.py's docstring) — returned as-is, same as apps.dashboard's
        # own plain-dict response, rather than forced through a strict
        # nested serializer.
        return Response(guide)
