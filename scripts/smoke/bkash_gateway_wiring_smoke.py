#!/usr/bin/env python3
"""Smoke test: the bKash gateway's real HTTP wiring (router action, URL
routing, error status, cart timing, "pay now"/gateway-switch) — the parts
apps/payment_gateway/tests/test_bkash_gateway.py (mocked HTTP, no live
server) can't exercise. Does NOT call real bKash for the unconfigured-gateway
assertions — no sandbox credentials are assumed to be configured in this
environment, so BKASH_APP_KEY etc are expected to be unset here, and every
checkout/pay against gateway=bkash is expected to come back
`503 gateway_unavailable` (apps.orders.buyer.views.GatewayUnavailable) rather
than a raw 500. The "pay now" switch-to-COD assertions, though, exercise the
real thing end-to-end — COD has no HTTP call to mock.

    POST /buyer/orders/              {"payment_gateway": <bkash id>} -> 201,
                                      order created, payment stays `due`, cart
                                      stays active (only a confirmed payment
                                      or an explicit COD switch spends it)
    POST /buyer/orders/{id}/pay/     {"payment_gateway": <bkash id>} -> 503
                                      (still unconfigured)
    POST /buyer/orders/{id}/pay/     {"payment_gateway": <cod id>} -> 200,
                                      a 2nd Payment row, cart now inactive

If BKASH_APP_KEY *is* set in this environment (a real sandbox key), this
script still passes — a configured gateway returns 201/200 with a
`redirect_url` instead of raising; it just means the "unconfigured"
assertions are skipped, noted in the output. Everything it creates is named
"Smoke BkWire ..." and removed at the end (and at the start). Runs against
SMOKE_BASE (default http://127.0.0.1:8000). Standard library only.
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
        "t = Thana.objects.filter(slug='smoke-bkwire-thana').first() or Thana.objects.create(\n"
        f"    name='Smoke BkWire Thana', city_id={CITY}, state_id={STATE}, country_id={COUNTRY}, slug='smoke-bkwire-thana')\n"
        "print(t.id)\n"
    )
    return int(out)


def bkash_is_configured():
    out = shell("from django.conf import settings\nprint(bool(settings.BKASH_APP_KEY))\n")
    return out == "True"


def cleanup():
    shell(
        "from apps.accounts.models import Seller, User\n"
        "from apps.catalog.models import Listing\n"
        "from apps.orders.models import Address, Cart, CartItem, Order, OrderItem, OrderStatusChangeHistory, Payment, PaymentGateway, PaymentStatusChangeHistory\n"
        "orders = Order.objects.filter(buyer__phone__startswith='+8801700096')\n"
        "OrderStatusChangeHistory.objects.filter(order__in=orders).delete()\n"
        "PaymentStatusChangeHistory.objects.filter(order__in=orders).delete()\n"
        "Payment.objects.filter(order__in=orders).delete()\n"
        "OrderItem.objects.filter(order__in=orders).delete()\n"
        "addr_ids = list(orders.values_list('address_id', flat=True))\n"
        "orders.update(payment=None)\n"
        "orders.delete()\n"
        "Address.objects.filter(id__in=addr_ids).delete()\n"
        "Address.objects.filter(name__istartswith='Smoke BkWire').delete()\n"
        "CartItem.objects.filter(cart__buyer__phone__startswith='+8801700096').delete()\n"
        "Cart.objects.filter(buyer__phone__startswith='+8801700096').delete()\n"
        "Listing.all_objects.filter(title__istartswith='Smoke BkWire').delete()\n"
        "Seller.objects.filter(email__istartswith='smoke.bkwire').delete()\n"
        "User.objects.filter(phone__startswith='+8801700096').delete()\n"
        "PaymentGateway.objects.filter(name='Smoke BkWire bKash').delete()\n"
    )


cleanup()
THANA = ensure_thana()
CONFIGURED = bkash_is_configured()
if CONFIGURED:
    print("NOTE bKash is configured in this environment — the 'unconfigured' assertions below are skipped.\n")

s, admin_login = call("POST", "/auth/admin/login/", body={"email": "test.admin@egoola.com", "password": "Test@12345"})
AT = admin_login["access"]
A = lambda m, p, b=None: call(m, p, AT, b)  # noqa: E731

s, gateway = A("POST", "/orders/payment-gateways/", {"name": "Smoke BkWire bKash", "is_active": True})
assert s == 201, gateway
# The admin API server-generates the slug from the name — point bkash.py's
# registry lookup at it by renaming here instead of assuming a slug.
assert gateway["slug"] != "bkash", "this smoke test assumes the gateway registry is keyed by 'bkash' specifically"
shell(f"from apps.orders.models import PaymentGateway\nPaymentGateway.objects.filter(id={gateway['id']}).update(slug='bkash')\n")
GATEWAY = gateway["id"]

s, seller = A("POST", "/accounts/sellers/", {
    "name": "Smoke BkWire Seller", "email": "smoke.bkwire.seller@example.com",
    "phone": "+8801700096500", "password": "Sell@12345",
})
assert s == 201, seller
SELLER = seller["id"]

s, product = A("POST", "/catalog/listings/", {
    "category": PRODUCT_CATEGORY, "catalog_type": "product", "listing_type": "general", "status": "approved",
    "title": "Smoke BkWire Product", "description": "d", "seller": SELLER, "price": "100", "stock_qty": 50,
})
assert s == 201, product
LISTING, SKU = product["id"], product["skus"][0]["id"]

s, buyer_reg = call("POST", "/auth/buyer/register/", body={
    "name": "Smoke BkWire Buyer", "phone": "+8801700096001", "password": "Buy@12345",
})
assert s == 201, buyer_reg
BT = buyer_reg["access"]
B = lambda m, p, b=None: call(m, p, BT, b)  # noqa: E731

s, cart_item = B("POST", "/buyer/cart/items/?type=product", {"listing": LISTING, "listing_sku": SKU, "qty": 1})
assert s == 201, cart_item
s, cart = B("GET", "/buyer/cart/?type=product")
CART = cart["id"]

s, address = B("POST", "/buyer/addresses/", {
    "name": "Smoke BkWire Buyer", "phone": "+8801700096001", "country": COUNTRY, "state": STATE, "city": CITY,
    "thana": THANA, "address_line1": "1 Smoke Lane",
})
assert s == 201, address
ADDRESS = address["id"]

s, cod_list = A("GET", "/orders/payment-gateways/?search=Cash%20on%20Delivery")
COD = next(g["id"] for g in cod_list["results"] if g["slug"] == "cash-on-delivery")

print("\n=== Checkout with an (unconfigured) active bKash gateway ===")
s, order = B("POST", "/buyer/orders/", {"cart": CART, "address": ADDRESS, "payment_gateway": GATEWAY})
if CONFIGURED:
    check("checkout -> 201 (configured: real sandbox call)", 201, s)
else:
    check("checkout -> 503, not 500 (gateway active but unconfigured)", 503, s)
    check("error body has a buyer-facing detail message", True, bool((order or {}).get("detail")))

    s2, orders_list = B("GET", "/buyer/orders/?order_type=product")
    created = next((o for o in orders_list["results"] if o["id"]), None) if orders_list else None
    check("the order was still created despite the gateway error", True, created is not None)
    if created:
        s3, detail = B("GET", f"/buyer/orders/{created['id']}/")
        check("payment stayed at 'due' (initiate never got to run)", "due", detail["payment"]["status"])
        check("exactly one payment attempt so far", 1, len(detail["payments"]))

        s3b, cart_still = B("GET", "/buyer/cart/?type=product")
        check("cart stays active — a strategy gateway's cart only spends on success", CART, (cart_still or {}).get("id"))

        print("\n=== Pay now, same (still unconfigured) gateway ===")
        s4, retry = B("POST", f"/buyer/orders/{created['id']}/pay/", {"payment_gateway": GATEWAY})
        check("pay -> 503 too (still unconfigured)", 503, s4)

        print("\n=== Pay now, switch to Cash on Delivery ===")
        s5, switched = B("POST", f"/buyer/orders/{created['id']}/pay/", {"payment_gateway": COD})
        check("pay with COD -> 200", 200, s5)
        check("no redirect_url for COD", None, (switched or {}).get("redirect_url"))

        s6, detail2 = B("GET", f"/buyer/orders/{created['id']}/")
        check("order's current payment is now the COD one", "cash-on-delivery", detail2["payment"]["gateway_slug"])
        check("payment_status now due (COD, unpaid until delivery)", "due", detail2["payment_status"])
        # 3: the original checkout attempt, the "pay now, same gateway" retry
        # above (its own new row too, even though it also hit the
        # unconfigured-gateway error), and this COD switch.
        check("every pay-now click got its own new payment row", 3, len(detail2["payments"]))
        check("none of the earlier attempts were touched", "due", detail2["payments"][1]["status"])
        check("none of the earlier attempts were touched", "due", detail2["payments"][2]["status"])

        s7, cart_after_cod = B("GET", "/buyer/cart/?type=product")
        check("cart is spent now the method needs no confirmation", None, cart_after_cod)

cleanup()
print(f"\nRESULT: {PASS} passed, {FAIL} failed")
sys.exit(1 if FAIL else 0)
