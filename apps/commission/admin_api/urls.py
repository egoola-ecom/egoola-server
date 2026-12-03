from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    CommissionEventViewSet,
    CommissionPaymentCreateView,
    CommissionPaymentViewSet,
    CommissionRateHistoryListView,
    PayoutRequestViewSet,
    PlatformSettingView,
    SellerCommissionRateViewSet,
    SellerWalletViewSet,
    WithdrawalCreateView,
    WithdrawalViewSet,
)

router = DefaultRouter()
router.register("rates", SellerCommissionRateViewSet, basename="commission-rate")
router.register("wallets", SellerWalletViewSet, basename="commission-wallet")
router.register("events", CommissionEventViewSet, basename="commission-event")
router.register("withdrawals", WithdrawalViewSet, basename="commission-withdrawal")
router.register("commission-payments", CommissionPaymentViewSet, basename="commission-payment")
router.register("payout-requests", PayoutRequestViewSet, basename="commission-payout-request")

urlpatterns = [
    path("settings/", PlatformSettingView.as_view(), name="commission-settings"),
    path("rates/history/", CommissionRateHistoryListView.as_view(), name="commission-rate-history"),
    path("withdrawals/create/", WithdrawalCreateView.as_view(), name="commission-withdrawal-create"),
    path("commission-payments/create/", CommissionPaymentCreateView.as_view(), name="commission-payment-create"),
    *router.urls,
]
