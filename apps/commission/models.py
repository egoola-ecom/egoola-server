"""
Commission, wallet and settlement — Phase 6/7 of the roadmap (Wallet/
Withdrawals + Commission Tracking). Every order (product, gig, or job) earns
the platform a commission once it's delivered/completed:

- Paid through a real gateway (its slug has a registered strategy — bKash,
  say): the platform already holds the buyer's money, so it owes the seller
  the net amount — that's `SellerWallet.platform_due`, paid out via a
  `Withdrawal`.
- COD (no registered strategy for the gateway's slug — `Order.payment_gateway`
  is always set, even for COD, which is its own `PaymentGateway` row) —
  including every job order today, since jobs have no payment/escrow flow
  yet: the seller collects the money directly and owes the platform its cut
  — that's `SellerWallet.due_to_platform`, paid via a `CommissionPayment`.

`CommissionEvent` is the append-only ledger (one row per order's commission
being earned/returned); `SellerWalletHistory` is the field-level change log
for `SellerWallet` itself. Nothing here is ever hard-deleted.
"""

from django.core.serializers.json import DjangoJSONEncoder
from django.db import models

from apps.core.models import AuditedModel


class CatalogType(models.TextChoices):
    """Product, gig, or job — the three things an order can be for. Kept
    local to this app (not apps.core.CatalogType, which is product/service
    only and shared by Listing/Cart/etc. for unrelated reasons) because a
    job order needs its own commission rate too."""

    PRODUCT = "product", "Product"
    SERVICE = "service", "Gig"
    JOB = "job", "Job"


class RateType(models.TextChoices):
    PERCENTAGE = "percentage", "Percentage"
    FIXED = "fixed", "Fixed"


class PaymentType(models.TextChoices):
    COD = "cod", "Cash on delivery"
    ONLINE = "online", "Online gateway"


class SettlementKind(models.TextChoices):
    # The seller holds the money (COD): they owe the platform its commission.
    SETTLED = "settled", "Settled (seller pays platform)"
    # The platform holds the money (a real gateway): it owes the seller a payout.
    PAID_OUT = "paid_out", "Paid out (platform pays seller)"


class CommissionEventType(models.TextChoices):
    EARNED = "earned", "Earned"
    RETURNED = "returned", "Returned"


class CommissionEventStatus(models.TextChoices):
    EARNED = "earned", "Earned"
    # Picked into a Withdrawal or CommissionPayment — never selectable again.
    INCLUDED = "included", "Included"


class PlatformSetting(AuditedModel):
    """Platform-wide settings — commission rates today, room for more kinds
    of settings later (hence the generic name, not CommissionSetting).
    Always exactly one row (id=1); see apps.commission.services.platform_settings()."""

    product_commission_type = models.CharField(
        db_column="productCommissionType", max_length=20, choices=RateType.choices, default=RateType.PERCENTAGE
    )
    product_commission_rate = models.DecimalField(db_column="productCommissionRate", max_digits=5, decimal_places=2, default=0)
    product_commission_cap = models.DecimalField(
        db_column="productCommissionCap", max_digits=12, decimal_places=2, null=True, blank=True
    )

    gig_commission_type = models.CharField(
        db_column="gigCommissionType", max_length=20, choices=RateType.choices, default=RateType.PERCENTAGE
    )
    gig_commission_rate = models.DecimalField(db_column="gigCommissionRate", max_digits=5, decimal_places=2, default=0)
    gig_commission_cap = models.DecimalField(
        db_column="gigCommissionCap", max_digits=12, decimal_places=2, null=True, blank=True
    )

    job_commission_type = models.CharField(
        db_column="jobCommissionType", max_length=20, choices=RateType.choices, default=RateType.PERCENTAGE
    )
    job_commission_rate = models.DecimalField(db_column="jobCommissionRate", max_digits=5, decimal_places=2, default=0)
    job_commission_cap = models.DecimalField(
        db_column="jobCommissionCap", max_digits=12, decimal_places=2, null=True, blank=True
    )

    # Days after delivered/completed an order can still be returned — a
    # CommissionEvent isn't selectable for Withdrawal/CommissionPayment
    # until this many days have passed (see CommissionEvent.eligible_at).
    return_window_days = models.PositiveIntegerField(db_column="returnWindowDays", default=10)

    class Meta:
        db_table = "platformSettings"

    def __str__(self):
        return "Platform settings"


class SellerCommissionRate(AuditedModel):
    """A seller's own commission rate for one catalog type, overriding
    PlatformSetting's for them. A seller with no row here uses the global
    rate for that type."""

    seller = models.ForeignKey(
        "accounts.Seller", on_delete=models.CASCADE, related_name="commission_rates", db_column="sellerId"
    )
    catalog_type = models.CharField(db_column="catalogType", max_length=10, choices=CatalogType.choices)
    rate_type = models.CharField(db_column="rateType", max_length=20, choices=RateType.choices)
    rate_value = models.DecimalField(db_column="rateValue", max_digits=5, decimal_places=2)
    cap_amount = models.DecimalField(db_column="capAmount", max_digits=12, decimal_places=2, null=True, blank=True)

    class Meta:
        db_table = "sellerCommissionRates"
        constraints = [
            models.UniqueConstraint(fields=["seller", "catalog_type"], name="unique_seller_commission_rate_catalog_type"),
        ]

    def __str__(self):
        return f"{self.seller_id} / {self.catalog_type}"


class CommissionRateHistory(AuditedModel):
    """Every change to a rate — platform-wide or one seller's — in one
    table. `seller` is null for a platform-wide change."""

    class Scope(models.TextChoices):
        PLATFORM = "platform", "Platform"
        SELLER = "seller", "Seller"

    scope = models.CharField(max_length=10, choices=Scope.choices)
    seller = models.ForeignKey(
        "accounts.Seller", on_delete=models.CASCADE, null=True, blank=True,
        related_name="commission_rate_changes", db_column="sellerId",
    )
    catalog_type = models.CharField(db_column="catalogType", max_length=10, choices=CatalogType.choices)

    prev_rate_type = models.CharField(db_column="prevRateType", max_length=20, choices=RateType.choices, null=True, blank=True)
    prev_rate_value = models.DecimalField(db_column="prevRateValue", max_digits=5, decimal_places=2, null=True, blank=True)
    prev_cap_amount = models.DecimalField(db_column="prevCapAmount", max_digits=12, decimal_places=2, null=True, blank=True)

    new_rate_type = models.CharField(db_column="newRateType", max_length=20, choices=RateType.choices)
    new_rate_value = models.DecimalField(db_column="newRateValue", max_digits=5, decimal_places=2)
    new_cap_amount = models.DecimalField(db_column="newCapAmount", max_digits=12, decimal_places=2, null=True, blank=True)

    note = models.TextField(null=True, blank=True)

    class Meta:
        db_table = "commissionRateHistories"
        ordering = ["-created_at"]


class SellerWallet(AuditedModel):
    """One row per seller — the running totals. Only ever changed inside
    apps.commission.services.post_wallet_change(), under a row lock, in the
    same transaction as the CommissionEvent/SellerWalletHistory row that
    explains the change."""

    seller = models.OneToOneField(
        "accounts.Seller", on_delete=models.CASCADE, related_name="wallet", db_column="sellerId"
    )

    # Every delivered/completed order's payable, COD or online — never
    # reduced by a return (see total_returned).
    total_earning = models.DecimalField(db_column="totalEarning", max_digits=14, decimal_places=2, default=0)
    total_returned = models.DecimalField(db_column="totalReturned", max_digits=14, decimal_places=2, default=0)
    # Every delivered/completed order's commission, COD or online.
    total_platform_commission = models.DecimalField(
        db_column="totalPlatformCommission", max_digits=14, decimal_places=2, default=0
    )

    # Currently owed — these are the two numbers a Withdrawal/CommissionPayment pays down.
    due_to_platform = models.DecimalField(db_column="dueToPlatform", max_digits=14, decimal_places=2, default=0)
    platform_due = models.DecimalField(db_column="platformDue", max_digits=14, decimal_places=2, default=0)

    # Cumulative, ever — due_to_platform = (commission earned from COD orders) - total_settled_to_platform.
    total_settled_to_platform = models.DecimalField(
        db_column="totalSettledToPlatform", max_digits=14, decimal_places=2, default=0
    )
    # Cumulative, ever — platform_due = (net earned from online orders) - total_paid_out_by_platform.
    total_paid_out_by_platform = models.DecimalField(
        db_column="totalPaidOutByPlatform", max_digits=14, decimal_places=2, default=0
    )

    last_settled_at = models.DateTimeField(db_column="lastSettledAt", null=True, blank=True)
    last_paid_out_at = models.DateTimeField(db_column="lastPaidOutAt", null=True, blank=True)

    class Meta:
        db_table = "sellerWallets"

    def __str__(self):
        return f"Wallet({self.seller_id})"


class CommissionEvent(AuditedModel):
    """The ledger: one row per order's commission being earned (or taken
    back on a return, once Phase 10 exists). Never edited or deleted —
    `status` moves earned -> included when it's picked into a Withdrawal or
    CommissionPayment, which is what stops it being selected twice."""

    seller = models.ForeignKey(
        "accounts.Seller", on_delete=models.PROTECT, related_name="commission_events", db_column="sellerId"
    )
    order = models.ForeignKey(
        "orders.Order", on_delete=models.PROTECT, null=True, blank=True,
        related_name="commission_events", db_column="orderId",
    )
    catalog_type = models.CharField(db_column="catalogType", max_length=10, choices=CatalogType.choices)
    payment_type = models.CharField(db_column="paymentType", max_length=10, choices=PaymentType.choices)
    event_type = models.CharField(db_column="eventType", max_length=10, choices=CommissionEventType.choices)
    # Not derived from payment_type at read time — stored directly, so a
    # future payment type that doesn't map 1:1 to cod/online never breaks this.
    settlement_kind = models.CharField(db_column="settlementKind", max_length=10, choices=SettlementKind.choices)

    order_payable = models.DecimalField(db_column="orderPayable", max_digits=12, decimal_places=2)
    rate_type = models.CharField(db_column="rateType", max_length=20, choices=RateType.choices)
    rate_value = models.DecimalField(db_column="rateValue", max_digits=5, decimal_places=2)
    cap_amount = models.DecimalField(db_column="capAmount", max_digits=12, decimal_places=2, null=True, blank=True)
    commission_amount = models.DecimalField(db_column="commissionAmount", max_digits=12, decimal_places=2)
    # Only set for a paid_out (online) event — what the seller is owed net of commission.
    seller_net_amount = models.DecimalField(
        db_column="sellerNetAmount", max_digits=12, decimal_places=2, null=True, blank=True
    )

    # order.delivered/completed_at + PlatformSetting.return_window_days at
    # the time this row was written — not selectable for Withdrawal/
    # CommissionPayment until this passes.
    eligible_at = models.DateTimeField(db_column="eligibleAt")
    status = models.CharField(
        max_length=10, choices=CommissionEventStatus.choices, default=CommissionEventStatus.EARNED
    )

    # The seller's wallet, right after this event was posted.
    total_earning_after = models.DecimalField(db_column="totalEarningAfter", max_digits=14, decimal_places=2)
    total_returned_after = models.DecimalField(db_column="totalReturnedAfter", max_digits=14, decimal_places=2)
    total_platform_commission_after = models.DecimalField(
        db_column="totalPlatformCommissionAfter", max_digits=14, decimal_places=2
    )
    due_to_platform_after = models.DecimalField(db_column="dueToPlatformAfter", max_digits=14, decimal_places=2)
    platform_due_after = models.DecimalField(db_column="platformDueAfter", max_digits=14, decimal_places=2)
    total_settled_to_platform_after = models.DecimalField(
        db_column="totalSettledToPlatformAfter", max_digits=14, decimal_places=2
    )
    total_paid_out_by_platform_after = models.DecimalField(
        db_column="totalPaidOutByPlatformAfter", max_digits=14, decimal_places=2
    )

    class Meta:
        db_table = "commissionEvents"
        ordering = ["-created_at"]
        constraints = [
            # One live "earned" row per order — same safeguard as
            # pigeon-nest's UQ_system_commission_history_live_order.
            models.UniqueConstraint(
                fields=["order"], condition=models.Q(event_type=CommissionEventType.EARNED),
                name="unique_earned_commission_event_per_order",
            ),
        ]
        indexes = [
            models.Index(fields=["seller", "settlement_kind", "status"], name="commission_event_select_idx"),
        ]

    def __str__(self):
        return f"{self.event_type} {self.commission_amount} (seller {self.seller_id})"


class SellerWalletHistory(AuditedModel):
    """Field-level change log for SellerWallet — every field's value before
    and after, as a JSON snapshot (not one column pair per field) so adding a
    wallet field later never needs a migration here."""

    wallet = models.ForeignKey(SellerWallet, on_delete=models.CASCADE, related_name="history", db_column="walletId")
    seller = models.ForeignKey(
        "accounts.Seller", on_delete=models.CASCADE, related_name="wallet_history", db_column="sellerId"
    )
    commission_event = models.ForeignKey(
        CommissionEvent, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="wallet_history_rows", db_column="commissionEventId",
    )
    # DjangoJSONEncoder so a Decimal wallet field serializes as a plain string.
    prev_snapshot = models.JSONField(db_column="prevSnapshot", encoder=DjangoJSONEncoder)
    new_snapshot = models.JSONField(db_column="newSnapshot", encoder=DjangoJSONEncoder)
    note = models.TextField(null=True, blank=True)

    class Meta:
        db_table = "sellerWalletHistories"
        ordering = ["-created_at"]


class Withdrawal(AuditedModel):
    """Platform -> seller: an admin hands over money against one or more
    `paid_out` CommissionEvents (see WithdrawalCommissionEvent), debiting
    `SellerWallet.platform_due`."""

    seller = models.ForeignKey(
        "accounts.Seller", on_delete=models.PROTECT, related_name="withdrawals", db_column="sellerId"
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    notes = models.TextField(null=True, blank=True)
    meta_data = models.JSONField(db_column="metaData", null=True, blank=True)
    attachment_path = models.CharField(db_column="attachmentPath", max_length=1000, null=True, blank=True)
    attachment_url = models.URLField(db_column="attachmentUrl", max_length=1000, null=True, blank=True)

    class Meta:
        db_table = "withdrawals"
        ordering = ["-created_at"]


class WithdrawalCommissionEvent(AuditedModel):
    """Pivot: which CommissionEvents a Withdrawal paid out."""

    withdrawal = models.ForeignKey(
        Withdrawal, on_delete=models.CASCADE, related_name="event_links", db_column="withdrawalId"
    )
    commission_event = models.ForeignKey(
        CommissionEvent, on_delete=models.PROTECT, related_name="withdrawal_links", db_column="commissionEventId"
    )

    class Meta:
        db_table = "withdrawalCommissionEvents"
        constraints = [
            models.UniqueConstraint(fields=["commission_event"], name="unique_commission_event_per_withdrawal"),
        ]


class CommissionPayment(AuditedModel):
    """Seller -> platform: an admin records money a seller handed over
    against one or more `settled` CommissionEvents (see
    CommissionPaymentCommissionEvent), debiting `SellerWallet.due_to_platform`."""

    seller = models.ForeignKey(
        "accounts.Seller", on_delete=models.PROTECT, related_name="commission_payments", db_column="sellerId"
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    notes = models.TextField(null=True, blank=True)
    meta_data = models.JSONField(db_column="metaData", null=True, blank=True)
    attachment_path = models.CharField(db_column="attachmentPath", max_length=1000, null=True, blank=True)
    attachment_url = models.URLField(db_column="attachmentUrl", max_length=1000, null=True, blank=True)

    class Meta:
        db_table = "commissionPayments"
        ordering = ["-created_at"]


class PayoutRequestStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"


class PayoutRequest(AuditedModel):
    """A seller asking the platform to pay out some of their `platform_due`.
    Doesn't move money itself — an admin approves it by picking the actual
    `paid_out` CommissionEvents to cover it (via services.create_withdrawal),
    which links the resulting Withdrawal back here."""

    seller = models.ForeignKey(
        "accounts.Seller", on_delete=models.CASCADE, related_name="payout_requests", db_column="sellerId"
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    notes = models.TextField(null=True, blank=True)
    attachment_path = models.CharField(db_column="attachmentPath", max_length=1000, null=True, blank=True)
    attachment_url = models.URLField(db_column="attachmentUrl", max_length=1000, null=True, blank=True)
    status = models.CharField(max_length=10, choices=PayoutRequestStatus.choices, default=PayoutRequestStatus.PENDING)
    decision_note = models.TextField(null=True, blank=True)
    withdrawal = models.ForeignKey(
        Withdrawal, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="payout_request", db_column="withdrawalId",
    )

    class Meta:
        db_table = "payoutRequests"
        ordering = ["-created_at"]

    def __str__(self):
        return f"PayoutRequest({self.seller_id}, {self.amount}, {self.status})"


class CommissionPaymentCommissionEvent(AuditedModel):
    """Pivot: which CommissionEvents a CommissionPayment settled."""

    commission_payment = models.ForeignKey(
        CommissionPayment, on_delete=models.CASCADE, related_name="event_links", db_column="commissionPaymentId"
    )
    commission_event = models.ForeignKey(
        CommissionEvent, on_delete=models.PROTECT, related_name="commission_payment_links", db_column="commissionEventId"
    )

    class Meta:
        db_table = "commissionPaymentCommissionEvents"
        constraints = [
            models.UniqueConstraint(fields=["commission_event"], name="unique_commission_event_per_payment"),
        ]
