from django.apps import AppConfig


class CommissionConfig(AppConfig):
    """Platform/seller commission rates, the per-order commission ledger,
    each seller's running wallet, and the withdrawal/commission-payment
    money movements against it."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.commission"
    label = "commission"
