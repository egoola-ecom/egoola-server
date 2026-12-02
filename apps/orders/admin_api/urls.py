from rest_framework.routers import DefaultRouter

from .views import AdminCartViewSet, AdminOrderViewSet, AdminPaymentGatewayViewSet, AdminPaymentViewSet

router = DefaultRouter()
router.register("carts", AdminCartViewSet, basename="admin-cart")
router.register("payment-gateways", AdminPaymentGatewayViewSet, basename="admin-payment-gateway")
router.register("payments", AdminPaymentViewSet, basename="admin-payment")
router.register("orders", AdminOrderViewSet, basename="admin-order")

urlpatterns = router.urls
