from django.apps import AppConfig


class PaymentGatewayConfig(AppConfig):
    """No models of its own (yet) — see apps/payment_gateway/gateways/ for
    why this is its own app: the one boundary meant to stay clean enough to
    pull out into its own service later, if/when that's ever needed."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.payment_gateway"
    label = "payment_gateway"
