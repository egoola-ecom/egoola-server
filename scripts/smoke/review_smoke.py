#!/usr/bin/env python3
"""Smoke test: Reviews (Phase 2a buyer review + public display, Phase 2b
seller/admin reply + moderation).

    POST   /buyer/reviews/                     buyer: {"order", "listing", "content"}
    GET    /buyer/reviews/                      buyer: my own reviews
    GET    /public/engagement/reviews/?listing= public: a listing's reviews (+ replies)
    GET    /seller/reviews/                     seller: reviews on my own listings
    POST   /seller/reviews/{id}/replies/        seller: reply
    GET    /engagement/reviews/                 admin: every review
    POST   /engagement/reviews/{id}/replies/    admin: reply
    DELETE /engagement/reviews/{id}/            admin: delete (moderation)

Write-once (no PATCH/PUT on a Review): a buyer reviews a listing exactly
once per (order, listing), only once that order is delivered/completed.
A reply's author is `creator_type`/`creator_name` (seller or admin) — there
is no separate actor field. Everything this creates is named "Smoke Rev ..."
and removed at the end (and at the start). Runs against SMOKE_BASE (default
http://127.0.0.1:8000). Standard library only.
"""
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

BASE = os.environ.get("SMOKE_BASE", "http://127.0.0.1:8000") + "/api/v1"
SERVER_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PRODUCT_CATEGORY = 18
COUNTRY, STATE, CITY = 126, 13, 8
PASS = FAIL = 0


def call(method, path, token=None, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers={"Content-Type": "application/json"})
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req) as resp:
            raw = resp.read()
            return resp.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as err:
        raw = err.read()
        try:
            return err.code, (json.loads(raw) if raw else None)
        except ValueError:
            return err.code, None


def check(label, expected, actual):
    global PASS, FAIL
    if expected == actual:
        PASS += 1
        print(f"OK   {label} (got {actual})")
    else:
        FAIL += 1
        print(f"FAIL {label} (expected {expected}, got {actual})")


def shell(code):
    out = subprocess.run(["python3", "manage.py", "shell", "-c", code], cwd=SERVER_DIR, capture_output=True, text=True).stdout
    return out.strip().splitlines()[-1] if out.strip() else ""


def ensure_thana():
    out = shell(
        "from apps.geography.models import Thana\n"
        "t = Thana.objects.filter(slug='smoke-rev-thana').first() or Thana.objects.create(\n"
        f"    name='Smoke Rev Thana', city_id={CITY}, state_id={STATE}, country_id={COUNTRY}, slug='smoke-rev-thana')\n"
        "print(t.id)\n"
    )
    return int(out)


def cleanup():
    shell(
        "from apps.accounts.models import Seller, User\n"
        "from apps.catalog.models import Listing\n"
        "from apps.engagement.models import Review, ReviewReply\n"
        "from apps.orders.models import Address, Order, OrderItem, OrderStatusChangeHistory, Payment, PaymentStatusChangeHistory\n"
        "orders = Order.objects.filter(buyer__phone__startswith='+8801700096')\n"
        "ReviewReply.objects.filter(review__order__in=orders).delete()\n"
        "Review.objects.filter(order__in=orders).delete()\n"
        "OrderStatusChangeHistory.objects.filter(order__in=orders).delete()\n"
        "PaymentStatusChangeHistory.objects.filter(order__in=orders).delete()\n"
        "Payment.objects.filter(order__in=orders).delete()\n"
        "OrderItem.objects.filter(order__in=orders).delete()\n"
        "addr_ids = list(orders.values_list('address_id', flat=True))\n"
        "orders.update(payment=None)\n"
        "orders.delete()\n"
        "Address.objects.filter(id__in=addr_ids).delete()\n"
        "Listing.all_objects.filter(title__istartswith='Smoke Rev').delete()\n"
        "Seller.objects.filter(email__istartswith='smoke.rev').delete()\n"
        "User.objects.filter(phone__startswith='+8801700096').delete()\n"
    )


cleanup()
THANA = ensure_thana()

s, admin_login = call("POST", "/auth/admin/login/", body={"email": "test.admin@egoola.com", "password": "Test@12345"})
AT = admin_login["access"]
A = lambda m, p, b=None: call(m, p, AT, b)  # noqa: E731

s, cod_list = A("GET", "/orders/payment-gateways/?search=Cash%20on%20Delivery")
GATEWAY = next(g["id"] for g in cod_list["results"] if g["slug"] == "cash-on-delivery")

s, seller = A("POST", "/accounts/sellers/", {
    "name": "Smoke Rev Seller", "email": "smoke.rev.seller@example.com",
    "phone": "+8801700096500", "password": "Sell@12345",
})
assert s == 201, seller
SELLER = seller["id"]

s, product = A("POST", "/catalog/listings/", {
    "category": PRODUCT_CATEGORY, "catalog_type": "product", "listing_type": "general", "status": "approved",
    "title": "Smoke Rev Product", "description": "d", "seller": SELLER, "price": "100", "stock_qty": 50,
})
assert s == 201, product
LISTING, SKU = product["id"], product["skus"][0]["id"]

s, seller_login = call("POST", "/auth/seller/login/", body={"phone": "+8801700096500", "password": "Sell@12345"})
assert s == 200, seller_login
ST = seller_login["access"]

s, buyer = call("POST", "/auth/buyer/register/", body={
    "name": "Smoke Rev Buyer", "phone": "+8801700096501", "email": "smoke.rev.buyer@example.com", "password": "Buy@12345",
})
assert s == 201, buyer
s, buyer_login = call("POST", "/auth/buyer/login/", body={"phone": "+8801700096501", "password": "Buy@12345"})
assert s == 200, buyer_login
BT = buyer_login["access"]
B = lambda m, p, b=None: call(m, p, BT, b)  # noqa: E731

s, addr = B("POST", "/buyer/addresses/", {
    "name": "Smoke Rev Addr", "phone": "+8801700096501", "country": COUNTRY, "state": STATE, "city": CITY,
    "thana": THANA, "address_line1": "House 1", "is_default": True,
})
assert s == 201, addr
ADDRESS = addr["id"]

s, cart_item = B("POST", "/buyer/cart/items/", {"listing": LISTING, "listing_sku": SKU, "qty": 1})
assert s == 201, cart_item
s, cart = B("GET", "/buyer/cart/?type=product")
CART = cart["id"]

s, order = B("POST", "/buyer/orders/", {"cart": CART, "address": ADDRESS, "payment_gateway": GATEWAY})
assert s == 201, order
ORDER = order["id"]

print("\n=== Setup: order must be delivered/completed before a review ===")
s, early = B("POST", "/buyer/reviews/", {"order": ORDER, "listing": LISTING, "content": "Too early"})
check("review on a pending order -> 400", 400, s)

s, jumped = A("PATCH", f"/orders/orders/{ORDER}/", {"status": "delivered"})
check("admin jumps order to delivered -> 200", 200, s)

print("\n=== Buyer: create review ===")
s, review = B("POST", "/buyer/reviews/", {"order": ORDER, "listing": LISTING, "content": "Smoke Rev: great product"})
check("create -> 201", 201, s)
REVIEW = review["id"] if s == 201 else None
check("replies starts empty", [], review.get("replies") if s == 201 else None)

s, dup = B("POST", "/buyer/reviews/", {"order": ORDER, "listing": LISTING, "content": "again"})
check("duplicate (order, listing) review -> 400", 400, s)

s, mine = B("GET", "/buyer/reviews/")
check("shows in my own reviews", True, any(r["id"] == REVIEW for r in mine["results"]) if s == 200 else False)

print("\n=== Public: listing reviews ===")
s, public_list = call("GET", f"/public/engagement/reviews/?listing={LISTING}")
check("public list -> 200", 200, s)
check("review visible, no auth needed", True, any(r["id"] == REVIEW for r in public_list["results"]) if s == 200 else False)

print("\n=== Seller: list + reply ===")
s, seller_list = call("GET", "/seller/reviews/", ST)
check("seller sees it in their own list", True, any(r["id"] == REVIEW for r in seller_list["results"]) if s == 200 else False)

s, _ = call("POST", f"/engagement/reviews/{REVIEW}/replies/", ST, {"content": "nope"})
check("seller token on admin reply route -> 403", 403, s)

s, seller_reply = call("POST", f"/seller/reviews/{REVIEW}/replies/", ST, {"content": "Thanks for the kind words!"})
check("seller reply -> 201", 201, s)
check("reply tagged as seller", "seller", seller_reply.get("creator_type") if s == 201 else None)
check("reply parent is null (depth 1 only)", None, seller_reply.get("parent") if s == 201 else None)

print("\n=== Admin: list, reply, delete ===")
s, admin_list = A("GET", "/engagement/reviews/?has_reply=true")
check("admin has_reply=true includes it", True, any(r["id"] == REVIEW for r in admin_list["results"]) if s == 200 else False)

s, admin_reply = A("POST", f"/engagement/reviews/{REVIEW}/replies/", {"content": "Logged, thank you."})
check("admin reply -> 201", 201, s)
check("reply tagged as admin", "admin", admin_reply.get("creator_type") if s == 201 else None)

s, with_both = call("GET", f"/public/engagement/reviews/?listing={LISTING}")
nested = next((r for r in with_both["results"] if r["id"] == REVIEW), None) if s == 200 else None
check("public view now nests both replies", 2, len(nested["replies"]) if nested else None)

s = A("DELETE", f"/engagement/reviews/{REVIEW}/")[0]
check("admin delete -> 204", 204, s)

s, gone = call("GET", f"/public/engagement/reviews/?listing={LISTING}")
check("gone from public list", False, any(r["id"] == REVIEW for r in gone["results"]) if s == 200 else None)

cleanup()
print(f"\nRESULT: {PASS} passed, {FAIL} failed")
sys.exit(1 if FAIL else 0)
