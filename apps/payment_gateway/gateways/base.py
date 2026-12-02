"""
Shared types a gateway's `initiate()` returns — not a behavior contract (see
apps.payment_gateway.gateways.__init__ for why there isn't one), just the one
piece of data checkout itself needs regardless of which gateway it's talking
to.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class GatewayInitiateResult:
    """What checkout needs back to send the buyer off-site: where to send
    their browser, and the id this gateway will hand back on its callback —
    stored on `Payment.gateway_txn_id` so the callback can find this same
    Payment row again without any session/auth on that request."""

    redirect_url: str
    gateway_txn_id: str
    raw_response: dict[str, Any] = field(default_factory=dict)


@dataclass
class GatewayCallbackResult:
    """What a gateway's own callback handling resolves to, for
    apps.orders.services.apply_gateway_callback_result to apply uniformly —
    `status` is always one of Payment.Status's values (imported from
    apps.orders for now; see the module docstring on decoupling that later)."""

    status: str
    gateway_txn_id: str | None
    raw_response: dict[str, Any] = field(default_factory=dict)


class GatewayConfigError(Exception):
    """Raised by a gateway when its own required settings (API keys, …)
    aren't set — the view layer turns this into a 503, not a 500, since it's
    an admin/ops problem (misconfigured gateway), not a bug."""


class PaymentGatewayStrategy(ABC):
    """One per gateway, keyed by `slug` (apps.payment_gateway.gateways.register).
    `initiate` is the only method checkout itself calls; everything past
    that (callback handling, execute/query calls) is this gateway's own
    business, driven by its own callback view."""

    slug: str

    @abstractmethod
    def initiate(self, payment) -> GatewayInitiateResult:
        """Called once, right after checkout creates `payment` (status
        `due`). Must not raise anything except `GatewayConfigError` for a
        config problem — anything else is a bug in the gateway module."""
