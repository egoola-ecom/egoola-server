from django.urls import path

from .buyer_views import FavouriteDeleteView, FavouriteListCreateView, ReviewListCreateView

urlpatterns = [
    path("favourites/", FavouriteListCreateView.as_view(), name="buyer-favourites"),
    path("favourites/<int:listing_id>/", FavouriteDeleteView.as_view(), name="buyer-favourites-delete"),
    path("reviews/", ReviewListCreateView.as_view(), name="buyer-reviews"),
]
