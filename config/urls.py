"""
Root URLconf.

Every API endpoint is versioned and grouped by app, per the Planning
document Section 4.3: /api/v1/<app>/... . Each app owns its own urls.py;
this file only wires the version prefix and the cross-cutting endpoints
(auth, schema/docs, admin).
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

API_V1 = [
    path("geography/", include("apps.geography.urls")),
    # Read-only lists that need no login (sign-up form dropdowns) — see
    # apps/geography/public_views.py.
    path("public/geography/", include("apps.geography.public_urls")),
    # Read-only catalog lists for browsing (the Buyer Panel): no login.
    path("public/catalog/", include("apps.catalog.public.urls")),
    path("public/sellers/", include("apps.accounts.public.urls")),
    # Read-only active-gateway list for the checkout form: no login.
    path("public/orders/", include("apps.orders.public.urls")),
    # A gateway's own no-auth callback (its hosted checkout redirects the
    # buyer's browser back here) — see apps.payment_gateway.gateways.bkash.views.
    path("public/payment-gateway/", include("apps.payment_gateway.urls")),
    # Read-only live-banner list for the buyer homepage: no login.
    path("public/cms/", include("apps.cms.public.urls")),
    # Read-only reviews (+ replies) list for a listing's detail page: no login.
    path("public/engagement/", include("apps.engagement.public_urls")),
    path("accounts/", include("apps.accounts.admin_api.urls")),
    # The logged-in seller's own endpoints (profile, resubmit, password).
    path("seller/", include("apps.accounts.seller.urls")),
    # The seller's own listings, job board (open jobs, my bids), and the
    # lookups for the listing form.
    path("seller/", include("apps.catalog.seller.urls")),
    path("seller/", include("apps.bidding.seller.urls")),
    # The seller's own orders (accept, reject, in_progress, shipped, delivered).
    path("seller/", include("apps.orders.seller.urls")),
    # The seller's own "Reviews" panel (list + reply).
    path("seller/", include("apps.engagement.seller_urls")),
    # The seller's own wallet, commission ledger, and effective rate.
    path("seller/", include("apps.commission.seller.urls")),
    # Bilingual (EN/BN), step-by-step Seller Guide content — see
    # apps.seller_guide.content.GUIDES.
    path("seller/", include("apps.seller_guide.urls")),
    # Login (one endpoint per actor table) + token refresh — see
    # apps.authentication. Kept as its own app/urls.py rather than
    # apps.accounts, since "prove who you are" and "manage Admin/Seller/
    # Buyer records" are different concerns.
    path("auth/", include("apps.authentication.urls")),
    path("catalog/", include("apps.catalog.admin_api.urls")),
    path("bidding/", include("apps.bidding.admin_api.urls")),
    path("orders/", include("apps.orders.admin_api.urls")),
    # The logged-in buyer's own profile, avatar, and password.
    path("buyer/", include("apps.accounts.buyer.urls")),
    # The logged-in buyer's own cart, wishlist, and job postings.
    path("buyer/", include("apps.orders.buyer.urls")),
    path("buyer/", include("apps.engagement.buyer_urls")),
    path("buyer/", include("apps.catalog.buyer.urls")),
    path("buyer/", include("apps.bidding.buyer.urls")),
    path("inquiries/", include("apps.inquiries.urls")),
    path("messaging/", include("apps.messaging.urls")),
    path("engagement/", include("apps.engagement.urls")),
    path("commission/", include("apps.commission.admin_api.urls")),
    path("notifications/", include("apps.notifications.urls")),
    path("cms/", include("apps.cms.urls")),
    path("dashboard/", include("apps.dashboard.urls")),
    # Admin-only: serves docs/*.md feature guides for the Admin Panel's
    # "Admin Guide" nav — see apps.admin_guide.guides.GUIDES.
    path("admin-guide/", include("apps.admin_guide.urls")),
]

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include(API_V1)),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="docs"),
]

# Serves files saved to MEDIA_ROOT (the local "bucket" stand-in, used only
# when DJANGO_ENV=local — see config/storage.py) over HTTP in development
# only — `static()` is a no-op unless DEBUG is on. Once DJANGO_ENV switches
# to a real environment, files are served directly from S3's own URLs
# instead, never through Django.
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
