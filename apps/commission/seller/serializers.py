from decimal import Decimal

from rest_framework import serializers

from .. import services
from ..models import CatalogType, CommissionEvent, PayoutRequest, SellerCommissionRate, SellerWallet


class SellerWalletSerializer(serializers.ModelSerializer):
    class Meta:
        model = SellerWallet
        fields = [
            "total_earning", "total_returned", "total_platform_commission",
            "due_to_platform", "platform_due",
            "total_settled_to_platform", "total_paid_out_by_platform",
            "last_settled_at", "last_paid_out_at", "updated_at",
        ]
        read_only_fields = fields


class CommissionEventSerializer(serializers.ModelSerializer):
    order_number = serializers.IntegerField(source="order_id", read_only=True)

    class Meta:
        model = CommissionEvent
        fields = [
            "id", "order", "order_number", "catalog_type", "payment_type", "event_type",
            "settlement_kind", "order_payable", "rate_type", "rate_value", "cap_amount",
            "commission_amount", "seller_net_amount", "eligible_at", "status", "created_at",
        ]
        read_only_fields = fields


class PayoutRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = PayoutRequest
        fields = [
            "id", "amount", "notes", "attachment_path", "attachment_url",
            "status", "decision_note", "withdrawal", "created_at", "updated_at",
        ]
        read_only_fields = fields


class PayoutRequestCreateSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal("0.01"))
    notes = serializers.CharField(required=False, allow_blank=True, allow_null=True)


class MyRateSerializer(serializers.Serializer):
    """The rate that actually applies to this seller for one catalog type —
    their own override if they have one, else the platform default."""

    catalog_type = serializers.ChoiceField(choices=CatalogType.choices)
    rate_type = serializers.CharField()
    rate_value = serializers.DecimalField(max_digits=5, decimal_places=2)
    cap_amount = serializers.DecimalField(max_digits=12, decimal_places=2, allow_null=True)
    source = serializers.SerializerMethodField()

    def get_source(self, obj):
        return obj["source"]

    @staticmethod
    def for_seller(seller_id):
        rows = []
        for catalog_type in CatalogType.values:
            rate_type, rate_value, cap_amount = services.effective_rate(seller_id, catalog_type)
            own = SellerCommissionRate.objects.filter(
                seller_id=seller_id, catalog_type=catalog_type
            ).exists()
            rows.append({
                "catalog_type": catalog_type, "rate_type": rate_type, "rate_value": rate_value,
                "cap_amount": cap_amount, "source": "seller" if own else "platform",
            })
        return rows
