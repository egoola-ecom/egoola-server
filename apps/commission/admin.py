from django.contrib import admin

from .models import (
    CommissionEvent,
    CommissionPayment,
    CommissionRateHistory,
    PayoutRequest,
    PlatformSetting,
    SellerCommissionRate,
    SellerWallet,
    SellerWalletHistory,
    Withdrawal,
)


@admin.register(PlatformSetting)
class PlatformSettingAdmin(admin.ModelAdmin):
    list_display = ("id", "product_commission_rate", "gig_commission_rate", "job_commission_rate", "return_window_days")


@admin.register(SellerCommissionRate)
class SellerCommissionRateAdmin(admin.ModelAdmin):
    list_display = ("id", "seller", "catalog_type", "rate_type", "rate_value", "cap_amount")
    list_filter = ("catalog_type", "rate_type")


@admin.register(CommissionRateHistory)
class CommissionRateHistoryAdmin(admin.ModelAdmin):
    list_display = ("id", "scope", "seller", "catalog_type", "new_rate_type", "new_rate_value", "created_at")
    list_filter = ("scope", "catalog_type")


@admin.register(SellerWallet)
class SellerWalletAdmin(admin.ModelAdmin):
    list_display = ("id", "seller", "total_earning", "due_to_platform", "platform_due")


@admin.register(CommissionEvent)
class CommissionEventAdmin(admin.ModelAdmin):
    list_display = ("id", "seller", "order", "catalog_type", "settlement_kind", "status", "commission_amount", "eligible_at")
    list_filter = ("catalog_type", "settlement_kind", "status", "event_type")


@admin.register(SellerWalletHistory)
class SellerWalletHistoryAdmin(admin.ModelAdmin):
    list_display = ("id", "seller", "commission_event", "created_at")


@admin.register(Withdrawal)
class WithdrawalAdmin(admin.ModelAdmin):
    list_display = ("id", "seller", "amount", "created_at")


@admin.register(CommissionPayment)
class CommissionPaymentAdmin(admin.ModelAdmin):
    list_display = ("id", "seller", "amount", "created_at")


@admin.register(PayoutRequest)
class PayoutRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "seller", "amount", "status", "withdrawal", "created_at")
    list_filter = ("status",)
