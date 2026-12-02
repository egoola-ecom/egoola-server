"""
Aggregates each gateway's own urls.py under its slug — adding a gateway means
adding one line here, nothing else outside its own sub-package.
"""

from django.urls import include, path

urlpatterns = [
    path("bkash/", include("apps.payment_gateway.gateways.bkash.urls")),
]
