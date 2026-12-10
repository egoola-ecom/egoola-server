"""Admin Guide: serves docs/*.md feature guides to the Admin Panel's
"Admin Guide" nav. See guides.GUIDES for the slug -> docs/ file registry."""

from django.conf import settings
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authentication.permissions import IsAdminActor

from .guides import GUIDES, GUIDES_BY_SLUG
from .serializers import GuideDetailSerializer, GuideSummarySerializer

DOCS_ROOT = settings.BASE_DIR / "docs"


class GuideListView(APIView):
    permission_classes = [IsAdminActor]

    def get(self, request):
        rows = sorted(GUIDES, key=lambda guide: guide.order)
        data = GuideSummarySerializer(rows, many=True).data
        return Response(data)


class GuideDetailView(APIView):
    permission_classes = [IsAdminActor]

    def get(self, request, slug):
        guide = GUIDES_BY_SLUG.get(slug)
        if guide is None:
            raise NotFound("No guide matches the given slug.")

        content = (DOCS_ROOT / guide.source_path).read_text()
        data = GuideDetailSerializer(
            {"slug": guide.slug, "title": guide.title, "icon": guide.icon, "order": guide.order, "content": content}
        ).data
        return Response(data)
