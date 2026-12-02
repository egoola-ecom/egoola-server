#!/usr/bin/env python3
"""Smoke test: commission earning on delivery (apps.commission.services.earn_from_order).

No HTTP API exists for commission yet (rates, withdrawals, commission
payments are a follow-up phase) — this drives the existing order checkout/
delivery HTTP endpoints, then reads apps.commission models directly via
`manage.py shell` to check the wallet and ledger.

Two orders for the same seller: one paid COD, one through a real gateway
(bKash), both delivered. Checks: commission computed from the seller's own
rate (set here, overriding the platform default), COD credits
due_to_platform, online credits platform_due, and a repeat delivered move
is a no-op (no second CommissionEvent).

Everything it creates is named "Smoke Comm ..." and removed at the end (and
at the start). Runs against SMOKE_BASE (default http://127.0.0.1:8000).
Standard library only.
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
    out = subprocess.run(["python3", "manage.py", "shell", "-c", code], cwd=SERVER_DIR, capture_output=True, text=True)
    if out.returncode != 0:
        print(out.stdout, out.stderr, file=sys.stderr)
        raise RuntimeError("shell command failed")
    return out.stdout.strip().splitlines()[-1] if out.stdout.strip() else ""


def ensure_thana():
    return int(shell(
        "from apps.geography.models import Thana\n"
        "t = Thana.objects.filter(slug='smoke-comm-thana').first() or Thana.objects.create(\n"
        f"    name='Smoke Comm Thana', city_id={CITY}, state_id={STATE}, country_id={COUNTRY}, slug='smoke-comm-thana')\n"
        "print(t.id)\n"
    ))


def wallet_json(seller_id):
    out = shell(
        "import json\n"
        "from apps.commission.models import SellerWallet\n"
        f"w = SellerWallet.objects.filter(seller_id={seller_id}).first()\n"
        "print(json.dumps({} if not w else {\n"
        "    'total_earning': str(w.total_earning), 'total_platform_commission': str(w.total_platform_commission),\n"
        "    'due_to_platform': str(w.due_to_platform), 'platform_due': str(w.platform_due),\n"
        "}))\n"
    )
    return json.loads(out) if out else {}


def event_count(order_id):
    return int(shell(
        "from apps.commission.models import CommissionEvent\n"
        f"print(CommissionEvent.objects.filter(order_id={order_id}, event_type='earned').count())\n"
    ))


def cleanup():
    shell(
        "from apps.accounts.models import Seller, User\n"
        "from apps.catalog.models import Listing\n"
        "from apps.commission.models import (\n"
        "    CommissionEvent, CommissionPayment, CommissionPaymentCommissionEvent, CommissionRateHistory,\n"
        "    SellerCommissionRate, SellerWallet, SellerWalletHistory, Withdrawal, WithdrawalCommissionEvent,\n"
        ")\n"
        "from apps.orders.models import Address, Order, OrderItem, OrderStatusChangeHistory, Payment, PaymentStatusChangeHistory\n"
        "sellers = Seller.objects.filter(email__istartswith='smoke.comm')\n"
        "orders = Order.objects.filter(seller__in=sellers)\n"
        "WithdrawalCommissionEvent.objects.filter(withdrawal__seller__in=sellers).delete()\n"
        "Withdrawal.objects.filter(seller__in=sellers).delete()\n"
        "CommissionPaymentCommissionEvent.objects.filter(commission_payment__seller__in=sellers).delete()\n"
        "CommissionPayment.objects.filter(seller__in=sellers).delete()\n"
        "SellerWalletHistory.objects.filter(seller__in=sellers).delete()\n"
        "CommissionEvent.objects.filter(seller__in=sellers).delete()\n"
        "CommissionRateHistory.objects.filter(seller__in=sellers).delete()\n"
        "SellerCommissionRate.objects.filter(seller__in=sellers).delete()\n"
        "SellerWallet.objects.filter(seller__in=sellers).delete()\n"
        "OrderStatusChangeHistory.objects.filter(order__in=orders).delete()\n"
        "PaymentStatusChangeHistory.objects.filter(order__in=orders).delete()\n"
        "Payment.objects.filter(order__in=orders).delete()\n"
        "OrderItem.objects.filter(order__in=orders).delete()\n"
        "addr_ids = list(orders.values_list('address_id', flat=True))\n"
        "orders.update(payment=None)\n"
        "orders.delete()\n"
        "Address.objects.filter(id__in=addr_ids).delete()\n"
        "Listing.all_objects.filter(title__istartswith='Smoke Comm').delete()\n"
        "sellers.delete()\n"
        "User.objects.filter(phone__startswith='+8801700098').delete()\n"
    )


cleanup()
THANA = ensure_thana()

s, admin_login = call("POST", "/auth/admin/login/", body={"email": "test.admin@egoola.com", "password": "Test@12345"})
AT = admin_login["access"]
A = lambda m, p, b=None: call(m, p, AT, b)  # noqa: E731

s, gateways = A("GET", "/orders/payment-gateways/?limit=50")
COD_GATEWAY = next(g["id"] for g in gateways["results"] if g["slug"] == "cash-on-delivery")
ONLINE_GATEWAY = next((g["id"] for g in gateways["results"] if g["slug"] != "cash-on-delivery"), None)
if ONLINE_GATEWAY is None:
    s, created = A("POST", "/orders/payment-gateways/", {"name": "Smoke Comm Bkash", "is_active": True})
    assert s == 201, created
    ONLINE_GATEWAY = created["id"]
    shell(
        "from apps.orders.models import PaymentGateway\n"
        f"g = PaymentGateway.objects.get(id={ONLINE_GATEWAY})\n"
        "g.slug = 'bkash'\n"
        "g.save(update_fields=['slug'])\n"
    )

print("\n=== Admin: rate config APIs ===")
s, original_settings = A("GET", "/commission/settings/")
assert s == 200, original_settings
ORIGINAL_WINDOW = original_settings["return_window_days"]
# No return-protection wait in this test: events are selectable the instant
# they're earned. Restored at the end — this setting is a shared singleton.
s, settings_patched = A("PATCH", "/commission/settings/", {"return_window_days": 0})
check("admin sets return_window_days=0 -> 200", 200, s)
check("return_window_days persisted", 0, settings_patched.get("return_window_days") if s == 200 else None)

s, seller = A("POST", "/accounts/sellers/", {
    "name": "Smoke Comm Seller", "email": "smoke.comm.seller@example.com",
    "phone": "+8801700098500", "password": "Sell@12345",
})
assert s == 201, seller
SELLER = seller["id"]

s, rate = A("POST", "/commission/rates/", {
    "seller": SELLER, "catalog_type": "product", "rate_type": "percentage", "rate_value": 10,
})
check("admin sets seller's own product rate -> 201", 201, s)
check("rate value persisted", "10.00", rate.get("rate_value") if s == 201 else None)

s, history = A("GET", f"/commission/rates/history/?seller={SELLER}")
check("rate change journaled", True, s == 200 and any(h["new_rate_value"] == "10.00" for h in history["results"]))

s, product = A("POST", "/catalog/listings/", {
    "category": PRODUCT_CATEGORY, "catalog_type": "product", "listing_type": "general", "status": "approved",
    "title": "Smoke Comm Product", "description": "d", "seller": SELLER, "price": "1000", "stock_qty": 50,
})
assert s == 201, product
LISTING, SKU = product["id"], product["skus"][0]["id"]

s, buyer = call("POST", "/auth/buyer/register/", body={
    "name": "Smoke Comm Buyer", "phone": "+8801700098501", "email": "smoke.comm.buyer@example.com", "password": "Buy@12345",
})
assert s == 201, buyer
s, buyer_login = call("POST", "/auth/buyer/login/", body={"phone": "+8801700098501", "password": "Buy@12345"})
assert s == 200, buyer_login
BT = buyer_login["access"]
B = lambda m, p, b=None: call(m, p, BT, b)  # noqa: E731

s, addr = B("POST", "/buyer/addresses/", {
    "name": "Smoke Comm Addr", "phone": "+8801700098501", "country": COUNTRY, "state": STATE, "city": CITY,
    "thana": THANA, "address_line1": "House 1", "is_default": True,
})
assert s == 201, addr
ADDRESS = addr["id"]


def place_order(gateway):
    s, item = B("POST", "/buyer/cart/items/", {"listing": LISTING, "listing_sku": SKU, "qty": 1})
    assert s == 201, item
    s, cart = B("GET", "/buyer/cart/?type=product")
    s, order = B("POST", "/buyer/orders/", {"cart": cart["id"], "address": ADDRESS, "payment_gateway": gateway})
    assert s == 201, order
    return order["id"]


print("\n=== COD order: delivered -> seller owes the platform ===")
COD_ORDER = place_order(COD_GATEWAY)
s, moved = A("PATCH", f"/orders/orders/{COD_ORDER}/", {"status": "delivered"})
check("admin delivers COD order -> 200", 200, s)
w = wallet_json(SELLER)
check("COD: total_earning = 1000.00", "1000.00", w.get("total_earning"))
check("COD: commission = 100.00 (10%)", "100.00", w.get("total_platform_commission"))
check("COD: due_to_platform = 100.00", "100.00", w.get("due_to_platform"))
check("COD: platform_due untouched", "0.00", w.get("platform_due"))
check("exactly one earned CommissionEvent", 1, event_count(COD_ORDER))

s, moved_again = A("PATCH", f"/orders/orders/{COD_ORDER}/", {"status": "delivered"})
check("re-delivering the same order is a no-op -> 200", 200, s)
check("still exactly one earned CommissionEvent", 1, event_count(COD_ORDER))

print("\n=== Online (bKash-slug) order: delivered -> platform owes the seller ===")
# Built directly via the ORM, not buyer checkout: a real bKash-slug gateway's
# Payment.initiate() would call the real sandbox over the network, which this
# smoke test has no business depending on. admin_set_status (the real hook
# under test) is still exercised exactly as the HTTP PATCH above exercised it.
ONLINE_ORDER = int(shell(
    "from apps.accounts.models import Seller, User\n"
    "from apps.core.models import ActorType\n"
    "from apps.orders.models import Order, OrderItem, PaymentGateway\n"
    "from apps.orders.services import admin_set_status\n"
    "seller = Seller.objects.get(email='smoke.comm.seller@example.com')\n"
    "buyer = User.objects.get(email='smoke.comm.buyer@example.com')\n"
    f"gateway = PaymentGateway.objects.get(id={ONLINE_GATEWAY})\n"
    "order = Order.objects.create(\n"
    "    buyer=buyer, seller=seller, order_type=Order.OrderType.PRODUCT, status=Order.Status.SHIPPED,\n"
    "    subtotal=2000, delivery_cost=0, discount=0, total=2000, payable=2000,\n"
    "    payment_status='paid', payment_gateway=gateway, gateway_slug=gateway.slug,\n"
    ")\n"
    f"OrderItem.objects.create(order=order, listing_id={LISTING}, title_snapshot='Smoke Comm Product',\n"
    "    price_snapshot=2000, qty=1, total=2000, subtotal=2000)\n"
    "class _Admin:\n"
    "    id, actor_type, name = None, ActorType.ADMIN, 'Smoke Comm Admin'\n"
    "admin_set_status(order, Order.Status.DELIVERED, _Admin())\n"
    "print(order.id)\n"
))
check("online order created and delivered", True, ONLINE_ORDER > 0)
w = wallet_json(SELLER)
check("online: total_earning = 3000.00 (cumulative, 1000 COD + 2000 online)", "3000.00", w.get("total_earning"))
check("online: commission = 300.00 (cumulative, 100 COD + 200 online)", "300.00", w.get("total_platform_commission"))
check("online: due_to_platform unchanged (COD-only)", "100.00", w.get("due_to_platform"))
check("online: platform_due = 1800.00 (2000 - 200 commission)", "1800.00", w.get("platform_due"))

print("\n=== Admin: wallet + events APIs agree with the shell-read wallet ===")
s, wallet_api = A("GET", f"/commission/wallets/{SELLER}/")
check("admin wallet detail -> 200", 200, s)
check("API wallet matches due_to_platform", w.get("due_to_platform"), wallet_api.get("due_to_platform") if s == 200 else None)
check("API wallet matches platform_due", w.get("platform_due"), wallet_api.get("platform_due") if s == 200 else None)

s, events = A("GET", f"/commission/events/?seller={SELLER}&selectable=true")
check("both events immediately selectable (return_window_days=0)", 2, len(events["results"]) if s == 200 else None)
COD_EVENT = next(e["id"] for e in events["results"] if e["settlement_kind"] == "settled")
ONLINE_EVENT = next(e["id"] for e in events["results"] if e["settlement_kind"] == "paid_out")

print("\n=== Admin: CommissionPayment (seller -> platform, settles the COD debt) ===")
s, payment = A("POST", "/commission/commission-payments/create/", {
    "seller": SELLER, "commission_events": [COD_EVENT], "notes": "Smoke Comm: seller paid in cash",
})
check("create commission payment -> 201", 201, s)
check("amount = 100.00", "100.00", payment.get("amount") if s == 201 else None)
w = wallet_json(SELLER)
check("due_to_platform cleared", "0.00", w.get("due_to_platform"))
check("platform_due still 1800.00 (untouched)", "1800.00", w.get("platform_due"))

s, reuse = A("POST", "/commission/commission-payments/create/", {"seller": SELLER, "commission_events": [COD_EVENT]})
check("re-including an already-settled event -> 400", 400, s)

print("\n=== Admin: Withdrawal (platform -> seller, pays out the online net) ===")
s, withdrawal = A("POST", "/commission/withdrawals/create/", {
    "seller": SELLER, "commission_events": [ONLINE_EVENT], "notes": "Smoke Comm: paid via bank transfer",
})
check("create withdrawal -> 201", 201, s)
check("amount = 1800.00", "1800.00", withdrawal.get("amount") if s == 201 else None)
w = wallet_json(SELLER)
check("platform_due cleared", "0.00", w.get("platform_due"))
check("due_to_platform still 0.00", "0.00", w.get("due_to_platform"))

s, reuse = A("POST", "/commission/withdrawals/create/", {"seller": SELLER, "commission_events": [ONLINE_EVENT]})
check("re-including an already-paid-out event -> 400", 400, s)

print("\n=== Seller: read-only wallet/events/rate ===")
s, seller_login = call("POST", "/auth/seller/login/", body={"phone": "+8801700098500", "password": "Sell@12345"})
assert s == 200, seller_login
ST = seller_login["access"]

s, my_wallet = call("GET", "/seller/wallet/", ST)
check("seller sees their own wallet -> 200", 200, s)
check("seller wallet due_to_platform = 0.00", "0.00", my_wallet.get("due_to_platform") if s == 200 else None)

s, my_events = call("GET", "/seller/commission-events/", ST)
check("seller sees both their own events", 2, len(my_events["results"]) if s == 200 else None)

s, my_rate = call("GET", "/seller/commission-rate/", ST)
product_rate = next((r for r in my_rate if r["catalog_type"] == "product"), None) if s == 200 else None
check("seller sees their own product rate override", "seller", product_rate["source"] if product_rate else None)
gig_rate = next((r for r in my_rate if r["catalog_type"] == "service"), None) if s == 200 else None
check("seller sees the platform default for gig (no override)", "platform", gig_rate["source"] if gig_rate else None)

s, restored = A("PATCH", "/commission/settings/", {"return_window_days": ORIGINAL_WINDOW})
check("return_window_days restored to its original value", ORIGINAL_WINDOW, restored.get("return_window_days") if s == 200 else None)

cleanup()
print(f"\nRESULT: {PASS} passed, {FAIL} failed")
sys.exit(1 if FAIL else 0)
