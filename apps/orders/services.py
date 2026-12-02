"""
Checkout and the order/payment status machines — the Decimal-safe money
math and the transition rules, shared by the buyer's own checkout/cancel,
the seller's own accept/reject/ship/deliver, and the admin override, so the
three surfaces can never drift on what moving an order (or its payment)
between statuses actually does. Every status move writes its own history
row (OrderStatusChangeHistory / PaymentStatusChangeHistory) — never skipped,
never done anywhere else.
"""

from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction

from apps.catalog.models import ListingSku
from apps.commission.services import earn_from_order
from apps.core.models import ActorType
from apps.payment_gateway.gateways import get_strategy

from .models import Address, Cart, Order, OrderItem, OrderStatusChangeHistory, Payment, PaymentStatusChangeHistory

TWO_PLACES = Decimal("0.01")


class _SystemActor:
    """The `actor` a gateway callback acts as — there's no logged-in user on
    that request (bKash calls it, not the buyer's authenticated session)."""

    id = None
    actor_type = ActorType.SYSTEM
    name = "System"


SYSTEM_ACTOR = _SystemActor()


def money(value):
    """Quantizes to exactly 2 decimal places, half-up — the one place every
    order/payment amount is rounded, so it never happens ad hoc with floor
    or ceil elsewhere."""
    return Decimal(value).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def _stamp(instance, actor):
    instance.updated_by, instance.updater_type, instance.updater_name = actor.id, actor.actor_type, actor.name


def _record_order_status(order, previous_status, actor, reason=None):
    OrderStatusChangeHistory.objects.create(
        order=order, user=order.buyer, seller=order.seller,
        previous_status=previous_status, current_status=order.status, reason=reason,
        created_by=actor.id, creator_type=actor.actor_type, creator_name=actor.name,
    )


def _record_payment_status(payment, previous_status, actor, meta_data=None, notes=None):
    PaymentStatusChangeHistory.objects.create(
        order=payment.order, user=payment.order.buyer, seller=payment.order.seller, payment=payment,
        previous_status=previous_status, current_status=payment.status, meta_data=meta_data, notes=notes,
        created_by=actor.id, creator_type=actor.actor_type, creator_name=actor.name,
    )


def _deactivate_source_cart(order):
    """The cart an order was built from is only actually spent once the
    order is truly settled: immediately for COD (see create_order_from_cart),
    or here — on a successful off-site payment, or a buyer's explicit
    switch to COD after one failed (see pay_order) — for anything else.
    Until then it stays active, so a failed bKash attempt never destroys
    it (the buyer can still retry or switch gateway from the same cart)."""
    Cart.objects.filter(order=order, is_active=True).update(is_active=False)


def _mark_checkout_payment_paid(order, actor):
    """COD: the cash is only actually collected on delivery. A no-op once
    the payment has already moved off `due` (e.g. an admin already marked
    it some other way)."""
    payment = order.payment
    if payment is None or payment.status != Payment.Status.DUE:
        return
    previous_status = payment.status
    payment.status = Payment.Status.PAID
    _stamp(payment, actor)
    payment.save()
    _record_payment_status(payment, previous_status, actor)

    order.payment_status = payment.status
    order.save(update_fields=["payment_status"])


def initiate_gateway_payment(payment):
    """Right after a Payment row is created at status `due` (checkout, or a
    later "pay now" attempt — see pay_order): if its gateway needs the buyer
    sent off-site (bKash — anything registered in
    apps.payment_gateway.gateways), kick that off and move the payment to
    `initiated`. COD (nothing registered for its slug) is a no-op —
    `payment` stays at `due`, and this returns `None` (nothing to redirect
    to)."""
    strategy = get_strategy(payment.gateway_slug)
    if strategy is None:
        return None
    result = strategy.initiate(payment)
    previous_status = payment.status
    payment.status = Payment.Status.INITIATED
    payment.gateway_txn_id = result.gateway_txn_id
    payment.meta_data = result.raw_response
    _stamp(payment, SYSTEM_ACTOR)
    payment.save()
    _record_payment_status(payment, previous_status, SYSTEM_ACTOR, meta_data=result.raw_response)

    order = payment.order
    order.payment_status = payment.status
    order.save(update_fields=["payment_status"])
    return result.redirect_url


def pay_order(order, payment_gateway, actor):
    """"Pay now" — shown on a `due`/`initiated`/`failed`/`cancelled` order
    (COD never charged yet, or a prior off-site attempt that didn't go
    through): a fresh Payment row for this attempt, never reusing an old
    one, so every attempt keeps its own full status history. Works the same
    whether the buyer retries the same gateway or switches (e.g. bKash
    failed -> COD) — the order's own payment_gateway/gateway_slug always
    track the most recent choice."""
    if order.status in (Order.Status.CANCELLED, Order.Status.REJECTED):
        raise ValueError("This order can no longer be paid.")
    if order.payment_status not in (
        Payment.Status.DUE, Payment.Status.INITIATED, Payment.Status.FAILED, Payment.Status.CANCELLED,
    ):
        raise ValueError("This order is already paid.")

    with transaction.atomic():
        payment = Payment.objects.create(
            order=order, user_id=order.buyer_id, user_type=Payment.UserType.USER, seller=order.seller,
            purpose=Payment.Purpose.CHECKOUT_PAYMENT, direction=Payment.Direction.DEBIT,
            amount=order.payable, method=payment_gateway.name, payment_gateway=payment_gateway,
            gateway_slug=payment_gateway.slug, status=Payment.Status.DUE,
            created_by=actor.id, creator_type=actor.actor_type, creator_name=actor.name,
        )
        _record_payment_status(payment, previous_status=None, actor=actor)

        order.payment = payment
        order.payment_gateway = payment_gateway
        order.gateway_slug = payment_gateway.slug
        order.payment_status = payment.status
        _stamp(order, actor)
        order.save(update_fields=[
            "payment", "payment_gateway", "gateway_slug", "payment_status",
            "updated_by", "updater_type", "updater_name",
        ])

        if get_strategy(payment_gateway.slug) is None:
            # COD (or any gateway needing no off-site confirmation): nothing
            # further to do — stays `due` until delivery, same as a fresh
            # checkout — and since there's no confirmation step to wait on,
            # the cart is spent now rather than left open indefinitely.
            _deactivate_source_cart(order)
            return None

    return initiate_gateway_payment(payment)


def set_payment_status(order, new_status, actor, notes=None):
    """Seller/admin manual override — "this order is paid" or (admin only;
    enforced by the caller, see apps.orders.admin_api/seller.serializers,
    not here) "this was wrongly marked paid, it isn't". Independent of the
    gateway-driven paths (pay_order/apply_gateway_callback_result) and of
    COD-on-delivery (_mark_checkout_payment_paid) — this is a person
    asserting it directly, not a gateway or a delivery event.

    PAID: the order's latest `due` payment is marked paid; if none exists
    (every attempt so far failed/was cancelled, or there's never been one),
    a fresh one is created at `due` first and immediately flipped — so the
    history always shows a `due` row before the `paid` one, same shape
    either way.

    DUE: reverts the order's current payment (must actually be `paid`) back
    to `due` — a correction, so `notes` saying why is expected practice but
    not enforced here (the admin serializer requires it at the API layer)."""
    if new_status == Payment.Status.PAID:
        if order.payment_status == Payment.Status.PAID:
            raise ValueError("This order is already paid.")
        payment = order.payments.filter(status=Payment.Status.DUE).order_by("-created_at").first()
        if payment is None:
            payment = Payment.objects.create(
                order=order, user_id=order.buyer_id, user_type=Payment.UserType.USER, seller=order.seller,
                purpose=Payment.Purpose.CHECKOUT_PAYMENT, direction=Payment.Direction.DEBIT,
                amount=order.payable, method=order.payment_gateway.name if order.payment_gateway else "Manual",
                payment_gateway=order.payment_gateway, gateway_slug=order.gateway_slug, status=Payment.Status.DUE,
                created_by=actor.id, creator_type=actor.actor_type, creator_name=actor.name,
            )
            _record_payment_status(payment, previous_status=None, actor=actor)
    elif new_status == Payment.Status.DUE:
        payment = order.payment
        if payment is None or payment.status != Payment.Status.PAID:
            raise ValueError("This order's payment isn't currently paid.")
    else:
        raise ValueError("Payment status can only be set to paid or due this way.")

    previous_status = payment.status
    payment.status = new_status
    _stamp(payment, actor)
    payment.save()
    _record_payment_status(payment, previous_status, actor, notes=notes)

    order.payment = payment
    order.payment_status = payment.status
    _stamp(order, actor)
    order.save(update_fields=["payment", "payment_status", "updated_by", "updater_type", "updater_name"])
    if new_status == Payment.Status.PAID:
        _deactivate_source_cart(order)
    return payment


def apply_gateway_callback_result(payment, result):
    """A gateway's callback view (no logged-in buyer on that request — see
    apps.payment_gateway.gateways.bkash.views) calls this with what it
    resolved the payment to. Idempotent: a payment already moved off
    `due`/`initiated` (paid already, or a previous callback already failed
    it) is left alone, so a gateway redelivering the same redirect/webhook
    twice can't move a settled payment backwards."""
    if payment.status not in (Payment.Status.DUE, Payment.Status.INITIATED):
        return payment
    previous_status = payment.status
    payment.status = result.status
    payment.gateway_txn_id = result.gateway_txn_id or payment.gateway_txn_id
    payment.meta_data = result.raw_response
    _stamp(payment, SYSTEM_ACTOR)
    payment.save()
    _record_payment_status(payment, previous_status, SYSTEM_ACTOR, meta_data=result.raw_response)

    order = payment.order
    order.payment_status = payment.status
    order.save(update_fields=["payment_status"])
    if result.status == Payment.Status.PAID:
        _deactivate_source_cart(order)
    return payment


# A seller moves an order forward one step at a time, rejecting only while
# it's still pending. Buyer cancellation and the admin override are their
# own functions below, not part of this map.
SELLER_TRANSITIONS = {
    Order.Status.PENDING: {Order.Status.ACCEPTED, Order.Status.REJECTED},
    Order.Status.ACCEPTED: {Order.Status.IN_PROGRESS},
    Order.Status.IN_PROGRESS: {Order.Status.SHIPPED},
    Order.Status.SHIPPED: {Order.Status.DELIVERED},
}

# A buyer may cancel any time before the seller has shipped it.
BUYER_CANCELLABLE_FROM = {Order.Status.PENDING, Order.Status.ACCEPTED, Order.Status.IN_PROGRESS}


def create_order_from_cart(cart, address, payment_gateway, actor):
    """Checkout: cart + a saved address + a payment gateway -> an Order, its
    OrderItems, a Payment (status `due`), and the opening history row on
    both. `address` is snapshotted onto a fresh Address row (editing or
    deleting the buyer's saved address later never changes a past order).

    The cart itself is only spent (`is_active=False`) here for a gateway with
    no confirmation step (COD — nothing registered in
    apps.payment_gateway.gateways for its slug): it's always owed, so there's
    nothing to wait on. A gateway that does confirm (bKash) leaves the cart
    active — `initiate_gateway_payment`/`apply_gateway_callback_result`
    deactivate it only once that payment actually succeeds, so a failed or
    abandoned off-site attempt never destroys it; the buyer can pay again or
    switch to COD from the same cart (see pay_order)."""
    if not cart.is_active:
        raise ValueError("This cart is no longer active.")
    if cart.seller_id is None:
        raise ValueError("A cart with no seller (admin-owned listings) can't be checked out yet.")
    items = list(cart.items.select_related("listing", "listing_sku").all())
    if not items:
        raise ValueError("This cart is empty.")

    with transaction.atomic():
        # Lock every SKU in this cart for the rest of the transaction, so two
        # concurrent checkouts racing for the last unit of stock can't both
        # pass the check below — the second one blocks here until the first
        # commits (or rolls back), then re-reads the now-current stock_qty.
        # The lock is released automatically when this `with` block ends.
        locked_skus = {
            sku.id: sku
            for sku in ListingSku.objects.select_for_update().filter(
                id__in=[item.listing_sku_id for item in items if item.listing_sku_id]
            )
        }
        for item in items:
            if item.listing_sku_id:
                item.listing_sku = locked_skus[item.listing_sku_id]

        problems = [
            f"{item.listing.title}: {item.unavailable_reason}"
            for item in items if item.unavailable_reason
        ]
        if problems:
            raise ValueError(" ".join(problems))

        subtotal = money(sum((item.line_subtotal for item in items), Decimal("0.00")))
        total = money(sum((item.listing_sku.price * item.units for item in items), Decimal("0.00")))
        delivery_cost = money(Decimal("0.00"))
        discount = money(Decimal("0.00"))
        payable = money(subtotal + delivery_cost - discount)

        order = Order.objects.create(
            buyer=cart.buyer, seller=cart.seller,
            order_type=Order.OrderType.PRODUCT if cart.cart_type == Cart.CatalogType.PRODUCT else Order.OrderType.SERVICE,
            subtotal=subtotal, delivery_cost=delivery_cost, discount=discount, total=total, payable=payable,
            payment_status=Payment.Status.DUE, payment_gateway=payment_gateway, gateway_slug=payment_gateway.slug,
            created_by=actor.id, creator_type=actor.actor_type, creator_name=actor.name,
        )
        _record_order_status(order, previous_status=None, actor=actor)

        for item in items:
            sku = item.listing_sku
            units = item.units
            price_snapshot = money(sku.price)
            OrderItem.objects.create(
                order=order, listing=item.listing, listing_sku=sku, title_snapshot=item.listing.title,
                price_snapshot=price_snapshot,
                price_type_snapshot=sku.price_type if item.duration is not None else None,
                qty=item.qty, duration=item.duration,
                total=money(price_snapshot * units), subtotal=money(item.unit_price * units),
                created_by=actor.id, creator_type=actor.actor_type, creator_name=actor.name,
            )

        order_address = Address.objects.create(
            addressable_type=Address.AddressableType.ORDER, addressable_id=order.id,
            name=address.name, phone=address.phone, country=address.country, state=address.state,
            city=address.city, thana=address.thana, address_line1=address.address_line1,
            address_line2=address.address_line2, zip=address.zip,
            created_by=actor.id, creator_type=actor.actor_type, creator_name=actor.name,
        )

        payment = Payment.objects.create(
            order=order, user_id=actor.id, user_type=Payment.UserType.USER, seller=cart.seller,
            purpose=Payment.Purpose.CHECKOUT_PAYMENT, direction=Payment.Direction.DEBIT,
            amount=payable, method=payment_gateway.name, payment_gateway=payment_gateway,
            gateway_slug=payment_gateway.slug, status=Payment.Status.DUE,
            created_by=actor.id, creator_type=actor.actor_type, creator_name=actor.name,
        )
        _record_payment_status(payment, previous_status=None, actor=actor)

        order.address, order.payment = order_address, payment
        order.save(update_fields=["address", "payment"])

        cart.order = order
        if get_strategy(payment_gateway.slug) is None:
            cart.is_active = False
        _stamp(cart, actor)
        cart.save()

    return order


def seller_set_status(order, new_status, actor, reason=None):
    """The seller's own accept / reject / in_progress / shipped / delivered
    moves — see SELLER_TRANSITIONS. Rejecting needs a reason (buyer-visible)."""
    allowed = SELLER_TRANSITIONS.get(order.status, set())
    if new_status not in allowed:
        raise ValueError(f"Cannot move an order from {order.status} to {new_status}.")
    if new_status == Order.Status.REJECTED and not reason:
        raise ValueError("A reason is required to reject an order.")

    with transaction.atomic():
        previous_status = order.status
        if new_status == Order.Status.REJECTED:
            order.rejected_reason = reason
        order.status = new_status
        _stamp(order, actor)
        order.save()
        _record_order_status(order, previous_status, actor, reason=reason if new_status == Order.Status.REJECTED else None)
        if new_status == Order.Status.DELIVERED:
            _mark_checkout_payment_paid(order, actor)
            earn_from_order(order, order.order_type, actor)
    return order


def buyer_cancel(order, actor, reason=None):
    """The buyer's own cancel — any time before the seller has shipped it."""
    if order.status not in BUYER_CANCELLABLE_FROM:
        raise ValueError("This order can no longer be cancelled.")
    with transaction.atomic():
        previous_status = order.status
        order.status = Order.Status.CANCELLED
        order.cancelled_reason = reason
        _stamp(order, actor)
        order.save()
        _record_order_status(order, previous_status, actor, reason=reason)
    return order


def admin_set_status(order, new_status, actor, reason=None):
    """Admin override: any status, at any time, no transition check."""
    with transaction.atomic():
        previous_status = order.status
        order.status = new_status
        if new_status == Order.Status.REJECTED:
            order.rejected_reason = reason
        elif new_status == Order.Status.CANCELLED:
            order.cancelled_reason = reason
        _stamp(order, actor)
        order.save()
        _record_order_status(order, previous_status, actor, reason=reason)
        if new_status == Order.Status.DELIVERED:
            _mark_checkout_payment_paid(order, actor)
            earn_from_order(order, order.order_type, actor)
    return order
