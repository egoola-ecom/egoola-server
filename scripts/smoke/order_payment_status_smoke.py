#!/usr/bin/env python3
"""Smoke test: seller/admin manual payment-status override, and the new
order-linked Payments list/detail APIs.

    POST /seller/orders/{id}/payment-status/  {"status": "paid"} only
    POST /orders/{id}/payment-status/          {"status": "paid"|"due", "notes"}
                                                "due" (revert) is admin-only
                                                and requires notes
    GET  /seller/payments/, /seller/payments/{id}/
    GET  /orders/payments/, /orders/payments/{id}/     (admin)

Marking paid reuses the order's existing `due` Payment row if there is one;
if every attempt so far failed/was cancelled (no `due` row), a fresh one is
created at `due` and immediately flipped — so there's always a `due` ->
`paid` history pair, not a payment that was simply born paid. Everything
this creates is named "Smoke OPSt ..." and removed at the end (and at the
start). Runs against SMOKE_BASE (default http://127.0.0.1:8000). Standard
library only.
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
    out = subprocess.run(["uv", "run", "manage.py", "shell", "-c", code], cwd=SERVER_DIR, capture_output=True, text=True).stdout
    return out.strip().splitlines()[-1] if out.strip() else ""


def ensure_thana():
    out = shell(
        "from apps.geography.models import Thana\n"
        "t = Thana.objects.filter(slug='smoke-opst-thana').first() or Thana.objects.create(\n"
        f"    name='Smoke OPSt Thana', city_id={CITY}, state_id={STATE}, country_id={COUNTRY}, slug='smoke-opst-thana')\n"
        "print(t.id)\n"
    )
    return int(out)


def cleanup():
    shell(
        "from apps.accounts.models import Seller, User\n"
        "from apps.catalog.models import Listing\n"
        "from apps.orders.models import Address, Cart, CartItem, Order, OrderItem, OrderStatusChangeHistory, Payment, PaymentStatusChangeHistory\n"
        "orders = Order.objects.filter(seller__email__istartswith='smoke.opst')\n"
        "OrderStatusChangeHistory.objects.filter(order__in=orders).delete()\n"
        "PaymentStatusChangeHistory.objects.filter(order__in=orders).delete()\n"
        "Payment.objects.filter(order__in=orders).delete()\n"
        "OrderItem.objects.filter(order__in=orders).delete()\n"
        "addr_ids = list(orders.values_list('address_id', flat=True))\n"
        "orders.update(payment=None)\n"
        "orders.delete()\n"
        "Address.objects.filter(id__in=addr_ids).delete()\n"
        "Address.objects.filter(name__istartswith='Smoke OPSt').delete()\n"
        "CartItem.objects.filter(cart__seller__email__istartswith='smoke.opst').delete()\n"
        "Cart.objects.filter(seller__email__istartswith='smoke.opst').delete()\n"
        "Listing.all_objects.filter(title__istartswith='Smoke OPSt').delete()\n"
        "Seller.objects.filter(email__istartswith='smoke.opst').delete()\n"
        "User.objects.filter(phone__startswith='+8801700098').delete()\n"
    )


cleanup()
THANA = ensure_thana()

s, admin_login = call("POST", "/auth/admin/login/", body={"email": "test.admin@egoola.com", "password": "Test@12345"})
AT = admin_login["access"]
A = lambda m, p, b=None: call(m, p, AT, b)  # noqa: E731

s, cod_list = A("GET", "/orders/payment-gateways/?search=Cash%20on%20Delivery")
GATEWAY = next(g["id"] for g in cod_list["results"] if g["slug"] == "cash-on-delivery")

s, seller = A("POST", "/accounts/sellers/", {
    "name": "Smoke OPSt Seller", "email": "smoke.opst.seller@example.com",
    "phone": "+8801700098500", "password": "Sell@12345",
})
assert s == 201, seller
SELLER = seller["id"]

s, product = A("POST", "/catalog/listings/", {
    "category": PRODUCT_CATEGORY, "catalog_type": "product", "listing_type": "general", "status": "approved",
    "title": "Smoke OPSt Product", "description": "d", "seller": SELLER, "price": "100", "stock_qty": 50,
})
assert s == 201, product
LISTING, SKU = product["id"], product["skus"][0]["id"]

s, buyer_reg = call("POST", "/auth/buyer/register/", body={
    "name": "Smoke OPSt Buyer", "phone": "+8801700098001", "password": "Buy@12345",
})
assert s == 201, buyer_reg
BT = buyer_reg["access"]
B = lambda m, p, b=None: call(m, p, BT, b)  # noqa: E731

s, addr = B("POST", "/buyer/addresses/", {
    "name": "Smoke OPSt Addr", "phone": "+8801711110004", "country": COUNTRY, "state": STATE, "city": CITY,
    "thana": THANA, "address_line1": "House 9",
})
assert s == 201, addr
ADDR = addr["id"]


def checkout():
    s, _ = call("POST", "/buyer/cart/items/?type=product", BT, {"listing": LISTING, "listing_sku": SKU, "qty": 1})
    assert s == 201, _
    s, summary = B("GET", "/buyer/cart/summary/")
    cart_id = next(c["id"] for c in summary["carts"] if c["seller"] and c["seller"]["id"] == SELLER and c["cart_type"] == "product")
    s, order = B("POST", "/buyer/orders/", {"cart": cart_id, "address": ADDR, "payment_gateway": GATEWAY})
    assert s == 201, order
    return order["id"]


ORDER_A = checkout()  # for the seller's own mark-paid
ORDER_B = checkout()  # for admin paid -> due revert
ORDER_C = checkout()  # for the "no due payment, create new" path

s, seller_login = call("POST", "/auth/seller/login/", body={"phone": "+8801700098500", "password": "Sell@12345"})
ST = seller_login["access"]
S = lambda m, p, b=None: call(m, p, ST, b)  # noqa: E731

print("\n=== Seller: mark paid (reuses the existing due payment) ===")
s, before = S("GET", f"/seller/orders/{ORDER_A}/")
check("starts due, one payment", ("due", 1), (before["payment_status"], len(before["payments"])))
before_payment_id = before["payment"]["id"]
s, marked = S("POST", f"/seller/orders/{ORDER_A}/payment-status/", {"status": "paid"})
check("seller mark-paid -> 200", 200, s)
check("order payment_status now paid", "paid", marked["payment_status"])
check("same payment row reused (not a new one)", (1, before_payment_id), (len(marked["payments"]), marked["payment"]["id"]))
check(
    "history gained a due -> paid row",
    True, any(h["previous_status"] == "due" and h["current_status"] == "paid" for h in marked["payment"]["status_histories"]),
)

print("\n=== Seller cannot revert paid -> due ===")
s, r = S("POST", f"/seller/orders/{ORDER_A}/payment-status/", {"status": "due"})
check("seller status=due -> 400 (not an allowed choice)", 400, s)

print("\n=== Seller cannot mark an already-paid order paid again ===")
s, r = S("POST", f"/seller/orders/{ORDER_A}/payment-status/", {"status": "paid"})
check("mark-paid on an already-paid order -> 400", 400, s)

print("\n=== Admin: mark paid, then revert (notes required) ===")
s, admin_marked = A("POST", f"/orders/orders/{ORDER_B}/payment-status/", {"status": "paid"})
check("admin mark-paid -> 200", 200, s)
check("order payment_status now paid", "paid", admin_marked["payment_status"])

s, r = A("POST", f"/orders/orders/{ORDER_B}/payment-status/", {"status": "due"})
check("revert without notes -> 400", 400, s)
s, reverted = A("POST", f"/orders/orders/{ORDER_B}/payment-status/", {"status": "due", "notes": "Smoke OPSt: payment actually never cleared"})
check("revert with notes -> 200", 200, s)
check("order payment_status back to due", "due", reverted["payment_status"])
check("payment itself back to due", "due", reverted["payment"]["status"])
check(
    "history gained a paid -> due row carrying the note",
    True, any(
        h["previous_status"] == "paid" and h["current_status"] == "due" and h["notes"] == "Smoke OPSt: payment actually never cleared"
        for h in reverted["payment"]["status_histories"]
    ),
)

print("\n=== No due payment exists -> mark-paid creates a fresh one ===")
shell(f"from apps.orders.models import Order, Payment\no = Order.objects.get(id={ORDER_C})\nPayment.objects.filter(order=o).update(status='cancelled')\no.payment_status = 'cancelled'\no.save(update_fields=['payment_status'])\n")
s, before_c = A("GET", f"/orders/orders/{ORDER_C}/")
check("set up: no due payment left", False, any(p["status"] == "due" for p in before_c["payments"]))
s, created = A("POST", f"/orders/orders/{ORDER_C}/payment-status/", {"status": "paid"})
check("mark-paid with no due payment -> 200", 200, s)
check("a 2nd payment row now exists", 2, len(created["payments"]))
check("the new one is paid", "paid", created["payment"]["status"])
check(
    "the new payment's own history shows due -> paid (not born paid)",
    True, any(h["previous_status"] == "due" and h["current_status"] == "paid" for h in created["payment"]["status_histories"]),
)

print("\n=== Payments list/detail APIs ===")
s, seller_payments = S("GET", "/seller/payments/")
check("seller payments list -> 200, cursor-shaped", True, s == 200 and all(k in seller_payments for k in ("next", "previous", "results")))
check("seller sees their own payments", True, any(p["order"] == ORDER_A for p in seller_payments["results"]))

s, filtered = S(f"GET", f"/seller/payments/?order={ORDER_A}")
check("seller order filter matches", True, all(p["order"] == ORDER_A for p in filtered["results"]))
PAYMENT_ID = filtered["results"][0]["id"]

s, seller_detail = S("GET", f"/seller/payments/{PAYMENT_ID}/")
check("seller payment detail -> 200", 200, s)
check("detail nests the order", ORDER_A, seller_detail["order"]["id"])
check("detail nests status_histories", True, len(seller_detail["status_histories"]) > 0)

s, admin_payments = A("GET", f"/orders/payments/?order={ORDER_C}")
check("admin payments list, order filter -> 2 rows", 2, admin_payments["results"] and len(admin_payments["results"]))
s, admin_detail = A("GET", f"/orders/payments/{admin_payments['results'][0]['id']}/")
check("admin payment detail nests order + buyer", "Smoke OPSt Buyer", admin_detail["order"]["buyer"]["name"])

cleanup()
print(f"\nRESULT: {PASS} passed, {FAIL} failed")
sys.exit(1 if FAIL else 0)
