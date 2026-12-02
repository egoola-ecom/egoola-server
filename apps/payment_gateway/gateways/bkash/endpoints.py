"""
bKash's own Tokenized Checkout (v1.2.0-beta) API paths — appended to
`settings.BKASH_PAYMENT_URL`. Kept as one enum so a path never gets typed
twice (and a typo in one call site doesn't silently diverge from another).

Not every bKash operation is used yet (only one-time checkout — see the
Phase 9b plan); only what gateway.py actually calls is listed here.

`CALLBACK_PATH` is the other side of the same idea: OUR OWN path (where
bKash redirects the buyer's browser back to), not one of bKash's — kept here
too so every bKash-related URL gateway.py needs is in this one file. Must
stay in sync with apps.payment_gateway.gateways.bkash.urls by hand (that
file's own "callback/" + the prefixes it's mounted under in
apps/payment_gateway/urls.py and config/urls.py) — there's no `reverse()`
indirection here on purpose.
"""

from enum import Enum

from django.conf import settings


class BkashEndpoint(str, Enum):
    GRANT_TOKEN = "/tokenized/checkout/token/grant"
    CREATE_PAYMENT = "/tokenized/checkout/create"
    EXECUTE_PAYMENT = "/tokenized/checkout/execute"
    QUERY_PAYMENT = "/tokenized/checkout/payment/status"


CALLBACK_PATH = "/api/v1/public/payment-gateway/bkash/callback/"


def callback_url() -> str:
    """The full URL bKash redirects the buyer's browser back to after
    payment — see apps.payment_gateway.gateways.bkash.urls and
    .views.BkashCallbackView."""
    return f"{settings.BACKEND_BASE_URL}{CALLBACK_PATH}"
