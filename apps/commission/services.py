"""
The one place a seller's commission is computed and their wallet changes —
`earn_from_order` is the only entry point the rest of the codebase calls
(from apps.orders.services on an order's delivered/completed move, and
apps.bidding.services on a job's completed move). Every wallet change goes
through `_post`, under a row lock, in the same transaction as the
CommissionEvent/SellerWalletHistory row that explains it — so the wallet can
never drift from its own ledger.
"""

from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.utils import timezone

from apps.payment_gateway.gateways import get_strategy

from .models import (
    CatalogType,
    CommissionEvent,
    CommissionEventStatus,
    CommissionEventType,
    CommissionPayment,
    CommissionPaymentCommissionEvent,
    CommissionRateHistory,
    PaymentType,
    PlatformSetting,
    RateType,
    SellerCommissionRate,
    SellerWallet,
    SellerWalletHistory,
    SettlementKind,
    Withdrawal,
    WithdrawalCommissionEvent,
)

TWO_PLACES = Decimal("0.01")

# Every field SellerWallet carries, besides its tracker/id/seller columns —
# what prev_snapshot/new_snapshot capture.
WALLET_FIELDS = [
    "total_earning",
    "total_returned",
    "total_platform_commission",
    "due_to_platform",
    "platform_due",
    "total_settled_to_platform",
    "total_paid_out_by_platform",
    "last_settled_at",
    "last_paid_out_at",
]

CATALOG_RATE_COLUMNS = {
    CatalogType.PRODUCT: ("product_commission_type", "product_commission_rate", "product_commission_cap"),
    CatalogType.SERVICE: ("gig_commission_type", "gig_commission_rate", "gig_commission_cap"),
    CatalogType.JOB: ("job_commission_type", "job_commission_rate", "job_commission_cap"),
}


def money(value) -> Decimal:
    return Decimal(value).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def platform_settings() -> PlatformSetting:
    """The one PlatformSetting row, created on first use."""
    row, _ = PlatformSetting.objects.get_or_create(id=1)
    return row


def effective_rate(seller_id: int, catalog_type: str) -> tuple[str, Decimal, Decimal | None]:
    """The seller's own rate for this catalog type if they have one, else
    the platform-wide one. Returns (rate_type, rate_value, cap_amount)."""
    own = SellerCommissionRate.objects.filter(seller_id=seller_id, catalog_type=catalog_type).first()
    if own:
        return own.rate_type, own.rate_value, own.cap_amount
    settings_row = platform_settings()
    type_col, rate_col, cap_col = CATALOG_RATE_COLUMNS[catalog_type]
    return getattr(settings_row, type_col), getattr(settings_row, rate_col), getattr(settings_row, cap_col)


def compute_commission(payable: Decimal, rate_type: str, rate_value: Decimal, cap_amount: Decimal | None) -> Decimal:
    """Never negative, never above the cap, and never above the payable
    itself (so the seller's net is never negative)."""
    raw = (payable * rate_value / Decimal(100)) if rate_type == RateType.PERCENTAGE else Decimal(rate_value)
    commission = money(max(Decimal("0.00"), raw))
    if cap_amount is not None:
        commission = min(commission, money(cap_amount))
    return min(commission, money(payable))


def _lock_wallet(seller_id: int) -> SellerWallet:
    SellerWallet.objects.get_or_create(seller_id=seller_id)
    return SellerWallet.objects.select_for_update().get(seller_id=seller_id)


def _snapshot(wallet: SellerWallet) -> dict:
    return {field: getattr(wallet, field) for field in WALLET_FIELDS}


def _post(wallet: SellerWallet, deltas: dict, actor, commission_event=None, note=None, set_fields: dict | None = None) -> SellerWallet:
    """Apply `deltas` (field -> amount to add) to `wallet`, plus any direct
    (non-additive) `set_fields` assignments, save it, and write the
    SellerWalletHistory row — so the snapshot reflects everything in one
    go. `wallet` must already be locked (see _lock_wallet), and this must
    run inside the caller's transaction."""
    prev = _snapshot(wallet)
    for field, delta in deltas.items():
        setattr(wallet, field, money(getattr(wallet, field) + delta))
    for field, value in (set_fields or {}).items():
        setattr(wallet, field, value)
    wallet.updated_by, wallet.updater_type, wallet.updater_name = actor.id, actor.actor_type, actor.name
    wallet.save()
    SellerWalletHistory.objects.create(
        wallet=wallet, seller_id=wallet.seller_id, commission_event=commission_event,
        prev_snapshot=prev, new_snapshot=_snapshot(wallet), note=note,
        created_by=actor.id, creator_type=actor.actor_type, creator_name=actor.name,
    )
    return wallet


def earn_from_order(order, catalog_type: str, actor, delivered_at=None) -> CommissionEvent | None:
    """An order became delivered/completed: work out its commission and
    credit the seller's wallet. Does nothing if it's zero, or the order
    already has a live `earned` CommissionEvent (safe to call more than
    once on the same order — e.g. a second delivered move from an admin
    override)."""
    if CommissionEvent.objects.filter(order=order, event_type=CommissionEventType.EARNED).exists():
        return None

    rate_type, rate_value, cap_amount = effective_rate(order.seller_id, catalog_type)
    payable = money(order.payable)
    commission_amount = compute_commission(payable, rate_type, rate_value, cap_amount)
    if commission_amount <= 0:
        return None

    # Order.payment_gateway is always set — even COD is its own PaymentGateway
    # row. The real discriminator is whether that gateway needs an off-site
    # confirmation step at all (see apps.orders.services.create_order_from_cart).
    is_cod = get_strategy(order.gateway_slug) is None
    payment_type = PaymentType.COD if is_cod else PaymentType.ONLINE
    settlement_kind = SettlementKind.SETTLED if is_cod else SettlementKind.PAID_OUT
    seller_net_amount = None if is_cod else money(payable - commission_amount)

    when = delivered_at or timezone.now()
    eligible_at = when + timedelta(days=platform_settings().return_window_days)

    with transaction.atomic():
        wallet = _lock_wallet(order.seller_id)
        deltas = {
            "total_earning": payable,
            "total_platform_commission": commission_amount,
        }
        if is_cod:
            deltas["due_to_platform"] = commission_amount
        else:
            deltas["platform_due"] = seller_net_amount

        event = CommissionEvent.objects.create(
            seller_id=order.seller_id, order=order, catalog_type=catalog_type,
            payment_type=payment_type, event_type=CommissionEventType.EARNED,
            settlement_kind=settlement_kind, order_payable=payable,
            rate_type=rate_type, rate_value=rate_value, cap_amount=cap_amount,
            commission_amount=commission_amount, seller_net_amount=seller_net_amount,
            eligible_at=eligible_at, status=CommissionEventStatus.EARNED,
            # *_after filled in just below, once the wallet is posted.
            total_earning_after=0, total_returned_after=0, total_platform_commission_after=0,
            due_to_platform_after=0, platform_due_after=0,
            total_settled_to_platform_after=0, total_paid_out_by_platform_after=0,
            created_by=actor.id, creator_type=actor.actor_type, creator_name=actor.name,
        )
        _post(wallet, deltas, actor, commission_event=event, note=f"Order #{order.id} delivered/completed")
        CommissionEvent.objects.filter(pk=event.pk).update(
            total_earning_after=wallet.total_earning,
            total_returned_after=wallet.total_returned,
            total_platform_commission_after=wallet.total_platform_commission,
            due_to_platform_after=wallet.due_to_platform,
            platform_due_after=wallet.platform_due,
            total_settled_to_platform_after=wallet.total_settled_to_platform,
            total_paid_out_by_platform_after=wallet.total_paid_out_by_platform,
        )
        event.refresh_from_db()
    return event


# ---- rate config, with history ----


def set_platform_rate(catalog_type: str, rate_type: str, rate_value: Decimal, cap_amount, actor, note=None):
    """Change one catalog type's platform-wide rate. A no-op (no history
    row) when nothing actually changes."""
    type_col, rate_col, cap_col = CATALOG_RATE_COLUMNS[catalog_type]
    with transaction.atomic():
        row = PlatformSetting.objects.select_for_update().get(pk=platform_settings().pk)
        prev_type, prev_value, prev_cap = getattr(row, type_col), getattr(row, rate_col), getattr(row, cap_col)
        if prev_type == rate_type and prev_value == rate_value and prev_cap == cap_amount:
            return row
        setattr(row, type_col, rate_type)
        setattr(row, rate_col, rate_value)
        setattr(row, cap_col, cap_amount)
        row.updated_by, row.updater_type, row.updater_name = actor.id, actor.actor_type, actor.name
        row.save()
        CommissionRateHistory.objects.create(
            scope=CommissionRateHistory.Scope.PLATFORM, seller=None, catalog_type=catalog_type,
            prev_rate_type=prev_type, prev_rate_value=prev_value, prev_cap_amount=prev_cap,
            new_rate_type=rate_type, new_rate_value=rate_value, new_cap_amount=cap_amount, note=note,
            created_by=actor.id, creator_type=actor.actor_type, creator_name=actor.name,
        )
    return row


def set_seller_rate(seller_id: int, catalog_type: str, rate_type: str, rate_value: Decimal, cap_amount, actor, note=None):
    """Create or change one seller's own rate for a catalog type."""
    with transaction.atomic():
        existing = SellerCommissionRate.objects.select_for_update().filter(
            seller_id=seller_id, catalog_type=catalog_type
        ).first()
        prev_type = existing.rate_type if existing else None
        prev_value = existing.rate_value if existing else None
        prev_cap = existing.cap_amount if existing else None
        if existing and prev_type == rate_type and prev_value == rate_value and prev_cap == cap_amount:
            return existing

        if existing:
            existing.rate_type, existing.rate_value, existing.cap_amount = rate_type, rate_value, cap_amount
            existing.updated_by, existing.updater_type, existing.updater_name = actor.id, actor.actor_type, actor.name
            existing.save()
            row = existing
        else:
            row = SellerCommissionRate.objects.create(
                seller_id=seller_id, catalog_type=catalog_type, rate_type=rate_type,
                rate_value=rate_value, cap_amount=cap_amount,
                created_by=actor.id, creator_type=actor.actor_type, creator_name=actor.name,
            )
        CommissionRateHistory.objects.create(
            scope=CommissionRateHistory.Scope.SELLER, seller_id=seller_id, catalog_type=catalog_type,
            prev_rate_type=prev_type, prev_rate_value=prev_value, prev_cap_amount=prev_cap,
            new_rate_type=rate_type, new_rate_value=rate_value, new_cap_amount=cap_amount, note=note,
            created_by=actor.id, creator_type=actor.actor_type, creator_name=actor.name,
        )
    return row


# ---- withdrawal (platform -> seller) and commission payment (seller -> platform) ----


def _collect_events(seller_id: int, event_ids: list[int], settlement_kind: str) -> list[CommissionEvent]:
    """Locks and validates the events a Withdrawal/CommissionPayment is
    about to include: must exist, belong to this seller, be the right
    settlement_kind, still `earned`, and past their return-protection
    window. Raises ValueError (not a DRF exception — this is a plain
    service function) naming exactly what's wrong."""
    events = list(
        CommissionEvent.objects.select_for_update()
        .filter(pk__in=event_ids, seller_id=seller_id)
        .order_by("id")
    )
    found_ids = {e.id for e in events}
    missing = set(event_ids) - found_ids
    if missing:
        raise ValueError(f"Not this seller's commission event(s): {sorted(missing)}")
    now = timezone.now()
    for e in events:
        if e.settlement_kind != settlement_kind:
            raise ValueError(f"Event #{e.id} is not a '{settlement_kind}' event.")
        if e.status != CommissionEventStatus.EARNED:
            raise ValueError(f"Event #{e.id} has already been included in a {e.status} batch.")
        if e.eligible_at > now:
            raise ValueError(f"Event #{e.id} is still inside its return-protection window (until {e.eligible_at}).")
    return events


def create_withdrawal(seller_id: int, event_ids: list[int], actor, notes=None, meta_data=None,
                       attachment_path=None, attachment_url=None) -> Withdrawal:
    """Platform -> seller: admin hands over money against one or more
    `paid_out` CommissionEvents. Debits SellerWallet.platform_due by their
    summed seller_net_amount, credits total_paid_out_by_platform."""
    if not event_ids:
        raise ValueError("Select at least one commission event.")
    with transaction.atomic():
        events = _collect_events(seller_id, event_ids, SettlementKind.PAID_OUT)
        amount = money(sum(e.seller_net_amount for e in events))

        withdrawal = Withdrawal.objects.create(
            seller_id=seller_id, amount=amount, notes=notes, meta_data=meta_data,
            attachment_path=attachment_path, attachment_url=attachment_url,
            created_by=actor.id, creator_type=actor.actor_type, creator_name=actor.name,
        )
        WithdrawalCommissionEvent.objects.bulk_create([
            WithdrawalCommissionEvent(
                withdrawal=withdrawal, commission_event=e,
                created_by=actor.id, creator_type=actor.actor_type, creator_name=actor.name,
            )
            for e in events
        ])
        CommissionEvent.objects.filter(pk__in=[e.id for e in events]).update(status=CommissionEventStatus.INCLUDED)

        wallet = _lock_wallet(seller_id)
        _post(
            wallet, {"platform_due": -amount, "total_paid_out_by_platform": amount}, actor,
            note=f"Withdrawal #{withdrawal.id}: {len(events)} event(s)",
            set_fields={"last_paid_out_at": timezone.now()},
        )
    return withdrawal


def create_commission_payment(seller_id: int, event_ids: list[int], actor, notes=None, meta_data=None,
                               attachment_path=None, attachment_url=None) -> CommissionPayment:
    """Seller -> platform: admin records money a seller handed over against
    one or more `settled` CommissionEvents. Debits
    SellerWallet.due_to_platform by their summed commission_amount, credits
    total_settled_to_platform."""
    if not event_ids:
        raise ValueError("Select at least one commission event.")
    with transaction.atomic():
        events = _collect_events(seller_id, event_ids, SettlementKind.SETTLED)
        amount = money(sum(e.commission_amount for e in events))

        payment = CommissionPayment.objects.create(
            seller_id=seller_id, amount=amount, notes=notes, meta_data=meta_data,
            attachment_path=attachment_path, attachment_url=attachment_url,
            created_by=actor.id, creator_type=actor.actor_type, creator_name=actor.name,
        )
        CommissionPaymentCommissionEvent.objects.bulk_create([
            CommissionPaymentCommissionEvent(
                commission_payment=payment, commission_event=e,
                created_by=actor.id, creator_type=actor.actor_type, creator_name=actor.name,
            )
            for e in events
        ])
        CommissionEvent.objects.filter(pk__in=[e.id for e in events]).update(status=CommissionEventStatus.INCLUDED)

        wallet = _lock_wallet(seller_id)
        _post(
            wallet, {"due_to_platform": -amount, "total_settled_to_platform": amount}, actor,
            note=f"CommissionPayment #{payment.id}: {len(events)} event(s)",
            set_fields={"last_settled_at": timezone.now()},
        )
    return payment
