from rest_framework import serializers


class GuideSummarySerializer(serializers.Serializer):
    """One row of the nav list — no `sections` (that's only fetched per-topic
    by GuideDetailView)."""

    slug = serializers.CharField()
    icon = serializers.CharField()
    order = serializers.IntegerField()
    title_en = serializers.CharField()
    title_bn = serializers.CharField()
    summary_en = serializers.CharField()
    summary_bn = serializers.CharField()
