from rest_framework.routers import DefaultRouter

from .public_views import PublicReviewViewSet

router = DefaultRouter()
router.register("reviews", PublicReviewViewSet, basename="public-review")

urlpatterns = router.urls
