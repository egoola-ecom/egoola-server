import django_filters
from django.utils import timezone

from .models import CommissionEvent, PayoutRequest, SellerWallet


class CommissionEventFilter(django_filters.FilterSet):
    """Admin/seller commission-ledger filters.

    - `seller` (admin only — a seller's own view is always scoped to them)
    - `catalog_type`: product / service / job
    - `settlement_kind`: settled (seller owes platform) / paid_out (platform owes seller)
    - `status`: earned / included
    - `selectable`: true — only rows a Withdrawal/CommissionPayment could
      include right now (status=earned and past the return-protection window).
    """

    selectable = django_filters.BooleanFilter(method="filter_selectable")

    class Meta:
        model = CommissionEvent
        fields = ["seller", "order", "catalog_type", "settlement_kind", "status"]

    def filter_selectable(self, queryset, name, value):
        from .models import CommissionEventStatus

        now = timezone.now()
        selectable = queryset.filter(status=CommissionEventStatus.EARNED, eligible_at__lte=now)
        return selectable if value else queryset.exclude(pk__in=selectable.values("pk"))


class SellerWalletFilter(django_filters.FilterSet):
    """Admin wallet list filters. `status`: due (anything currently owed
    either way) / clear (nothing owed either way)."""

    status = django_filters.ChoiceFilter(choices=[("due", "Due"), ("clear", "Clear")], method="filter_status")

    class Meta:
        model = SellerWallet
        fields = ["seller"]

    def filter_status(self, queryset, name, value):
        if value == "due":
            return queryset.exclude(due_to_platform=0, platform_due=0)
        return queryset.filter(due_to_platform=0, platform_due=0)


class PayoutRequestFilter(django_filters.FilterSet):
    class Meta:
        model = PayoutRequest
        fields = ["seller", "status"]
