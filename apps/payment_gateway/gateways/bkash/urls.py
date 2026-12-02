from django.urls import path

from .views import BkashCallbackView

urlpatterns = [
    path("callback/", BkashCallbackView.as_view(), name="public-bkash-callback"),
]
