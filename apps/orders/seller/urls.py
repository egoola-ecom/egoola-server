from rest_framework.routers import DefaultRouter

from .views import SellerOrderViewSet, SellerPaymentViewSet

router = DefaultRouter()
router.register("orders", SellerOrderViewSet, basename="seller-order")
router.register("payments", SellerPaymentViewSet, basename="seller-payment")

urlpatterns = router.urls
