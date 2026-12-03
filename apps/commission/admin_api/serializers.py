from rest_framework import serializers

from ..models import (
    CommissionEvent,
    CommissionPayment,
    CommissionRateHistory,
    PayoutRequest,
    PlatformSetting,
    SellerCommissionRate,
    SellerWallet,
    Withdrawal,
)


class PlatformSettingSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlatformSetting
        fields = [
            "id",
            "product_commission_type", "product_commission_rate", "product_commission_cap",
            "gig_commission_type", "gig_commission_rate", "gig_commission_cap",
            "job_commission_type", "job_commission_rate", "job_commission_cap",
            "return_window_days", "updated_at",
        ]
        read_only_fields = fields


class PlatformRateChangeSerializer(serializers.Serializer):
    """One row of a PATCH /commission/settings/ body."""

    catalog_type = serializers.ChoiceField(choices=["product", "service", "job"])
    rate_type = serializers.ChoiceField(choices=["percentage", "fixed"])
    rate_value = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=0)
    cap_amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0, allow_null=True, required=False)
    note = serializers.CharField(required=False, allow_blank=True, allow_null=True)


class SellerCommissionRateSerializer(serializers.ModelSerializer):
    seller_name = serializers.CharField(source="seller.name", read_only=True)

    class Meta:
        model = SellerCommissionRate
        fields = ["id", "seller", "seller_name", "catalog_type", "rate_type", "rate_value", "cap_amount", "updated_at"]
        read_only_fields = ["id", "seller_name", "updated_at"]


class SellerRateChangeSerializer(serializers.Serializer):
    seller = serializers.IntegerField()
    catalog_type = serializers.ChoiceField(choices=["product", "service", "job"])
    rate_type = serializers.ChoiceField(choices=["percentage", "fixed"])
    rate_value = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=0)
    cap_amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0, allow_null=True, required=False)
    note = serializers.CharField(required=False, allow_blank=True, allow_null=True)


class CommissionRateHistorySerializer(serializers.ModelSerializer):
    seller_name = serializers.CharField(source="seller.name", read_only=True)

    class Meta:
        model = CommissionRateHistory
        fields = [
            "id", "scope", "seller", "seller_name", "catalog_type",
            "prev_rate_type", "prev_rate_value", "prev_cap_amount",
            "new_rate_type", "new_rate_value", "new_cap_amount",
            "note", "creator_name", "created_at",
        ]
        read_only_fields = fields


class SellerWalletSerializer(serializers.ModelSerializer):
    seller_name = serializers.CharField(source="seller.name", read_only=True)
    seller_phone = serializers.CharField(source="seller.phone", read_only=True)

    class Meta:
        model = SellerWallet
        fields = [
            "id", "seller", "seller_name", "seller_phone",
            "total_earning", "total_returned", "total_platform_commission",
            "due_to_platform", "platform_due",
            "total_settled_to_platform", "total_paid_out_by_platform",
            "last_settled_at", "last_paid_out_at", "updated_at",
        ]
        read_only_fields = fields


class CommissionEventSerializer(serializers.ModelSerializer):
    seller_name = serializers.CharField(source="seller.name", read_only=True)
    order_number = serializers.IntegerField(source="order_id", read_only=True)

    class Meta:
        model = CommissionEvent
        fields = [
            "id", "seller", "seller_name", "order", "order_number", "catalog_type", "payment_type",
            "event_type", "settlement_kind", "order_payable", "rate_type", "rate_value", "cap_amount",
            "commission_amount", "seller_net_amount", "eligible_at", "status", "created_at",
        ]
        read_only_fields = fields


class _BatchCreateSerializer(serializers.Serializer):
    """Shared shape of a Withdrawal/CommissionPayment create request."""

    seller = serializers.IntegerField()
    commission_events = serializers.ListField(child=serializers.IntegerField(), allow_empty=False)
    notes = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    meta_data = serializers.JSONField(required=False, allow_null=True)


class WithdrawalCreateSerializer(_BatchCreateSerializer):
    pass


class CommissionPaymentCreateSerializer(_BatchCreateSerializer):
    pass


class WithdrawalSerializer(serializers.ModelSerializer):
    seller_name = serializers.CharField(source="seller.name", read_only=True)
    commission_event_ids = serializers.SerializerMethodField()

    class Meta:
        model = Withdrawal
        fields = [
            "id", "seller", "seller_name", "amount", "notes", "meta_data",
            "attachment_path", "attachment_url", "commission_event_ids",
            "creator_name", "created_at",
        ]
        read_only_fields = fields

    def get_commission_event_ids(self, obj):
        return list(obj.event_links.values_list("commission_event_id", flat=True))


class PayoutRequestSerializer(serializers.ModelSerializer):
    seller_name = serializers.CharField(source="seller.name", read_only=True)

    class Meta:
        model = PayoutRequest
        fields = [
            "id", "seller", "seller_name", "amount", "notes",
            "attachment_path", "attachment_url", "status", "decision_note",
            "withdrawal", "creator_name", "created_at", "updated_at",
        ]
        read_only_fields = fields


class PayoutRequestApproveSerializer(serializers.Serializer):
    commission_events = serializers.ListField(child=serializers.IntegerField(), allow_empty=False)
    notes = serializers.CharField(required=False, allow_blank=True, allow_null=True)


class PayoutRequestRejectSerializer(serializers.Serializer):
    decision_note = serializers.CharField(required=False, allow_blank=True, allow_null=True)


class CommissionPaymentSerializer(serializers.ModelSerializer):
    seller_name = serializers.CharField(source="seller.name", read_only=True)
    commission_event_ids = serializers.SerializerMethodField()

    class Meta:
        model = CommissionPayment
        fields = [
            "id", "seller", "seller_name", "amount", "notes", "meta_data",
            "attachment_path", "attachment_url", "commission_event_ids",
            "creator_name", "created_at",
        ]
        read_only_fields = fields

    def get_commission_event_ids(self, obj):
        return list(obj.event_links.values_list("commission_event_id", flat=True))
