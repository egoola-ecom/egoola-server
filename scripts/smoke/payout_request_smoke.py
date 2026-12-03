#!/usr/bin/env python3
"""Smoke test: seller-initiated payout requests (apps.commission.PayoutRequest).

A seller asks for a payout of (some of) their platform_due, with an
attachment. Admin approves (picks the actual paid_out CommissionEvent(s),
which creates the real Withdrawal via services.create_withdrawal) or rejects.

Builds its own seller/order (online gateway, delivered) directly via the ORM
to get a wallet with platform_due > 0, same technique as commission_smoke.py.
Everything it creates is named "Smoke Payout ..." and removed at the end (and
at the start). Runs against SMOKE_BASE (default http://127.0.0.1:8000).
Standard library only.
"""
import json
import mimetypes
import os
import subprocess
import sys
import urllib.error
import urllib.request
import uuid

BASE = os.environ.get("SMOKE_BASE", "http://127.0.0.1:8000") + "/api/v1"
SERVER_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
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


def call_multipart(method, path, token, fields, file_field=None, filename=None, file_bytes=None):
    """Minimal multipart/form-data POST — stdlib only, no `requests`."""
    boundary = uuid.uuid4().hex
    parts = []
    for name, value in fields.items():
        parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n")
    body = "".join(parts).encode()
    if file_field is not None:
        ctype = mimetypes.guess_type(filename)[0] or "application/octet-stream"
        header = (
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"{file_field}\"; filename=\"{filename}\"\r\n"
            f"Content-Type: {ctype}\r\n\r\n"
        ).encode()
        body += header + file_bytes + b"\r\n"
    body += f"--{boundary}--\r\n".encode()

    req = urllib.request.Request(BASE + path, data=body, method=method, headers={
        "Content-Type": f"multipart/form-data; boundary={boundary}",
    })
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
    out = subprocess.run(["python3", "manage.py", "shell", "-c", code], cwd=SERVER_DIR, capture_output=True, text=True)
    if out.returncode != 0:
        print(out.stdout, out.stderr, file=sys.stderr)
        raise RuntimeError("shell command failed")
    return out.stdout.strip().splitlines()[-1] if out.stdout.strip() else ""


def wallet_json(seller_id):
    out = shell(
        "import json\n"
        "from apps.commission.models import SellerWallet\n"
        f"w = SellerWallet.objects.filter(seller_id={seller_id}).first()\n"
        "print(json.dumps({} if not w else {'platform_due': str(w.platform_due)}))\n"
    )
    return json.loads(out) if out else {}


def cleanup():
    shell(
        "from apps.accounts.models import Seller, User\n"
        "from apps.catalog.models import Listing\n"
        "from apps.commission.models import (\n"
        "    CommissionEvent, CommissionRateHistory, PayoutRequest, SellerCommissionRate,\n"
        "    SellerWallet, SellerWalletHistory, Withdrawal, WithdrawalCommissionEvent,\n"
        ")\n"
        "from apps.orders.models import Order, OrderItem, Payment\n"
        "sellers = Seller.objects.filter(email__istartswith='smoke.payout')\n"
        "orders = Order.objects.filter(seller__in=sellers)\n"
        "PayoutRequest.objects.filter(seller__in=sellers).delete()\n"
        "WithdrawalCommissionEvent.objects.filter(withdrawal__seller__in=sellers).delete()\n"
        "Withdrawal.objects.filter(seller__in=sellers).delete()\n"
        "SellerWalletHistory.objects.filter(seller__in=sellers).delete()\n"
        "CommissionEvent.objects.filter(seller__in=sellers).delete()\n"
        "CommissionRateHistory.objects.filter(seller__in=sellers).delete()\n"
        "SellerCommissionRate.objects.filter(seller__in=sellers).delete()\n"
        "SellerWallet.objects.filter(seller__in=sellers).delete()\n"
        "OrderItem.objects.filter(order__in=orders).delete()\n"
        "orders.update(payment=None)\n"
        "Payment.objects.filter(order__in=orders).delete()\n"
        "orders.delete()\n"
        "Listing.all_objects.filter(title__istartswith='Smoke Payout').delete()\n"
        "sellers.delete()\n"
        "User.objects.filter(phone__startswith='+8801700099').delete()\n"
    )


cleanup()

s, admin_login = call("POST", "/auth/admin/login/", body={"email": "test.admin@egoola.com", "password": "Test@12345"})
AT = admin_login["access"]
A = lambda m, p, b=None: call(m, p, AT, b)  # noqa: E731

s, original_settings = A("GET", "/commission/settings/")
ORIGINAL_WINDOW = original_settings["return_window_days"]
A("PATCH", "/commission/settings/", {"return_window_days": 0})

s, seller = A("POST", "/accounts/sellers/", {
    "name": "Smoke Payout Seller", "email": "smoke.payout.seller@example.com",
    "phone": "+8801700099500", "password": "Sell@12345",
})
assert s == 201, seller
SELLER = seller["id"]

s, rate = A("POST", "/commission/rates/", {
    "seller": SELLER, "catalog_type": "product", "rate_type": "percentage", "rate_value": 10,
})
assert s == 201, rate

s, product = A("POST", "/catalog/listings/", {
    "category": 18, "catalog_type": "product", "listing_type": "general", "status": "approved",
    "title": "Smoke Payout Product", "description": "d", "seller": SELLER, "price": "1000", "stock_qty": 50,
})
assert s == 201, product
LISTING = product["id"]

s, buyer = call("POST", "/auth/buyer/register/", body={
    "name": "Smoke Payout Buyer", "phone": "+8801700099501", "email": "smoke.payout.buyer@example.com", "password": "Buy@12345",
})
assert s == 201, buyer

print("\n=== Setup: online order delivered -> platform owes the seller ===")
ORDER = int(shell(
    "from apps.accounts.models import Seller, User\n"
    "from apps.core.models import ActorType\n"
    "from apps.orders.models import Order, OrderItem, PaymentGateway\n"
    "from apps.orders.services import admin_set_status\n"
    "seller = Seller.objects.get(email='smoke.payout.seller@example.com')\n"
    "buyer = User.objects.get(email='smoke.payout.buyer@example.com')\n"
    "gateway = PaymentGateway.objects.exclude(slug='cash-on-delivery').first()\n"
    "order = Order.objects.create(\n"
    "    buyer=buyer, seller=seller, order_type=Order.OrderType.PRODUCT, status=Order.Status.SHIPPED,\n"
    "    subtotal=2000, delivery_cost=0, discount=0, total=2000, payable=2000,\n"
    "    payment_status='paid', payment_gateway=gateway, gateway_slug=gateway.slug,\n"
    ")\n"
    f"OrderItem.objects.create(order=order, listing_id={LISTING}, title_snapshot='Smoke Payout Product',\n"
    "    price_snapshot=2000, qty=1, total=2000, subtotal=2000)\n"
    "class _Admin:\n"
    "    id, actor_type, name = None, ActorType.ADMIN, 'Smoke Payout Admin'\n"
    "admin_set_status(order, Order.Status.DELIVERED, _Admin())\n"
    "print(order.id)\n"
))
check("online order created and delivered", True, ORDER > 0)
w = wallet_json(SELLER)
PLATFORM_DUE = w.get("platform_due")
check("platform_due = 1800.00 (2000 - 10% default commission)", "1800.00", PLATFORM_DUE)

s, seller_login = call("POST", "/auth/seller/login/", body={"phone": "+8801700099500", "password": "Sell@12345"})
assert s == 200, seller_login
ST = seller_login["access"]

print("\n=== Seller: create payout request (with attachment), over platform_due -> 400 ===")
s, over = call_multipart("POST", "/seller/payout-requests/", ST, {"amount": "5000.00"})
check("over-platform_due request -> 400", 400, s)

print("\n=== Seller: create payout request within platform_due, with attachment ===")
s, req = call_multipart(
    "POST", "/seller/payout-requests/", ST, {"amount": "1800.00", "notes": "Smoke Payout: please pay out"},
    file_field="attachment", filename="proof.txt", file_bytes=b"smoke payout proof",
)
check("create payout request -> 201", 201, s)
check("amount persisted", "1800.00", req.get("amount") if s == 201 else None)
check("status pending", "pending", req.get("status") if s == 201 else None)
check("attachment stored", True, bool(req.get("attachment_path")) if s == 201 else False)
REQUEST_ID = req["id"]

s, mine = call("GET", "/seller/payout-requests/", ST)
check("seller sees their own request", True, s == 200 and any(r["id"] == REQUEST_ID for r in mine["results"]))

print("\n=== Admin: sees pending request, approves it against the real event ===")
s, pending = A("GET", "/commission/payout-requests/?status=pending")
check("admin sees pending request", True, s == 200 and any(r["id"] == REQUEST_ID for r in pending["results"]))

s, events = A(f"GET", f"/commission/events/?seller={SELLER}&selectable=true")
ONLINE_EVENT = next(e["id"] for e in events["results"] if e["settlement_kind"] == "paid_out")

s, approved = A("POST", f"/commission/payout-requests/{REQUEST_ID}/approve/", {"commission_events": [ONLINE_EVENT]})
check("approve -> 200", 200, s)
check("status approved", "approved", approved.get("status") if s == 200 else None)
check("withdrawal linked", True, bool(approved.get("withdrawal")) if s == 200 else False)

w = wallet_json(SELLER)
check("platform_due cleared by the resulting Withdrawal", "0.00", w.get("platform_due"))

s, reapprove = A("POST", f"/commission/payout-requests/{REQUEST_ID}/approve/", {"commission_events": [ONLINE_EVENT]})
check("re-approving an already-decided request -> 400", 400, s)

print("\n=== Admin: reject flow on a second request ===")
ORDER2 = int(shell(
    "from apps.accounts.models import Seller, User\n"
    "from apps.core.models import ActorType\n"
    "from apps.orders.models import Order, OrderItem, PaymentGateway\n"
    "from apps.orders.services import admin_set_status\n"
    "seller = Seller.objects.get(email='smoke.payout.seller@example.com')\n"
    "buyer = User.objects.get(email='smoke.payout.buyer@example.com')\n"
    "gateway = PaymentGateway.objects.exclude(slug='cash-on-delivery').first()\n"
    "order = Order.objects.create(\n"
    "    buyer=buyer, seller=seller, order_type=Order.OrderType.PRODUCT, status=Order.Status.SHIPPED,\n"
    "    subtotal=1000, delivery_cost=0, discount=0, total=1000, payable=1000,\n"
    "    payment_status='paid', payment_gateway=gateway, gateway_slug=gateway.slug,\n"
    ")\n"
    f"OrderItem.objects.create(order=order, listing_id={LISTING}, title_snapshot='Smoke Payout Product',\n"
    "    price_snapshot=1000, qty=1, total=1000, subtotal=1000)\n"
    "class _Admin:\n"
    "    id, actor_type, name = None, ActorType.ADMIN, 'Smoke Payout Admin'\n"
    "admin_set_status(order, Order.Status.DELIVERED, _Admin())\n"
    "print(order.id)\n"
))
w = wallet_json(SELLER)
check("platform_due = 900.00 after second online order", "900.00", w.get("platform_due"))

s, req2 = call_multipart("POST", "/seller/payout-requests/", ST, {"amount": "900.00"})
check("second payout request -> 201", 201, s)
REQUEST2_ID = req2["id"]

s, rejected = A("POST", f"/commission/payout-requests/{REQUEST2_ID}/reject/", {"decision_note": "Smoke Payout: wrong bank details"})
check("reject -> 200", 200, s)
check("status rejected", "rejected", rejected.get("status") if s == 200 else None)
check("decision note persisted", "Smoke Payout: wrong bank details", rejected.get("decision_note") if s == 200 else None)

w = wallet_json(SELLER)
check("platform_due untouched by a rejected request", "900.00", w.get("platform_due"))

s, rereject = A("POST", f"/commission/payout-requests/{REQUEST2_ID}/reject/", {})
check("re-rejecting an already-decided request -> 400", 400, s)

s, restored = A("PATCH", "/commission/settings/", {"return_window_days": ORIGINAL_WINDOW})
check("return_window_days restored to its original value", ORIGINAL_WINDOW, restored.get("return_window_days") if s == 200 else None)

cleanup()
print(f"\nRESULT: {PASS} passed, {FAIL} failed")
sys.exit(1 if FAIL else 0)
