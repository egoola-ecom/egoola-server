from django.urls import path

from .views import GuideDetailView, GuideListView

urlpatterns = [
    path("guides/", GuideListView.as_view(), name="seller-guide-list"),
    path("guides/<slug:slug>/", GuideDetailView.as_view(), name="seller-guide-detail"),
]
