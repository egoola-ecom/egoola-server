from rest_framework.routers import DefaultRouter

from .seller_views import SellerReviewViewSet

router = DefaultRouter()
router.register("reviews", SellerReviewViewSet, basename="seller-review")

urlpatterns = router.urls
