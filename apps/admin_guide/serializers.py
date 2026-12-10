from rest_framework import serializers


class GuideSummarySerializer(serializers.Serializer):
    """One row of the nav list — no `content` (that's only fetched per-guide
    by GuideDetailView, so the list stays small even as guides grow)."""

    slug = serializers.CharField()
    title = serializers.CharField()
    icon = serializers.CharField()
    order = serializers.IntegerField()


class GuideDetailSerializer(GuideSummarySerializer):
    content = serializers.CharField()
