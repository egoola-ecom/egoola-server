"""
Payment gateway strategies — one sub-package per gateway (`bkash/`, and
whichever real gateway comes next), each registered here by the
`PaymentGateway.slug` (an admin-managed DB row, see apps.orders.models) it
answers for. Checkout only needs one thing from a gateway: `initiate(payment)`
— does it need the buyer sent off-site (bKash), or is it COD-style (nothing
registered, nothing to do)? Everything past that point (the callback shape,
execute/query calls) is gateway-specific and lives in that gateway's own
sub-package and its own callback view — real gateways don't share a callback
contract any more than they share a request/response shape, so forcing one
here would just be a leaky abstraction.

This whole app is kept free of any Django model so it's the one boundary in
this codebase meant to stay clean enough to pull out into its own
microservice later (strategy + registry stay as-is; only the handful of
`apps.orders` imports in each gateway sub-package — Payment.Status, mostly —
would need to become this app's own enum/DTOs at that point, with
apps.orders translating at the boundary instead).

Importing a gateway's sub-package (bkash, below) runs its `@register`
decorator as a side effect — this is the one place that has to happen, so
every other file just does `get_strategy(slug)` without caring which
gateways exist.
"""

_REGISTRY = {}


def register(strategy_cls):
    """Class decorator: instantiates once and files it under its own slug."""
    _REGISTRY[strategy_cls.slug] = strategy_cls()
    return strategy_cls


def get_strategy(slug):
    return _REGISTRY.get(slug)


from .bkash import gateway as _bkash  # noqa: E402, F401 — side-effecting import, must stay last
