from rest_framework.routers import DefaultRouter

from .views import AdminFavouriteViewSet, AdminReviewViewSet

router = DefaultRouter()
router.register("favourites", AdminFavouriteViewSet, basename="admin-favourite")
router.register("reviews", AdminReviewViewSet, basename="admin-review")

urlpatterns = router.urls
