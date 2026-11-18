from django.urls import path

from .views import BuyerAvatarView, BuyerChangePasswordView, BuyerMeView

urlpatterns = [
    path("me/", BuyerMeView.as_view(), name="buyer-me"),
    path("me/avatar/", BuyerAvatarView.as_view(), name="buyer-me-avatar"),
    path("me/change-password/", BuyerChangePasswordView.as_view(), name="buyer-me-change-password"),
]
