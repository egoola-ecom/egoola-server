from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import MyCommissionEventViewSet, MyPayoutRequestViewSet, MyRateView, MyWalletView

router = DefaultRouter()
router.register("commission-events", MyCommissionEventViewSet, basename="my-commission-event")
router.register("payout-requests", MyPayoutRequestViewSet, basename="my-payout-request")

urlpatterns = [
    path("wallet/", MyWalletView.as_view(), name="my-wallet"),
    path("commission-rate/", MyRateView.as_view(), name="my-commission-rate"),
    *router.urls,
]
