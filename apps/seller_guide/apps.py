from django.apps import AppConfig


class SellerGuideConfig(AppConfig):
    """Bilingual (English/Bangla), step-by-step "how this works" content for
    sellers — shown by Seller Web and the Seller App's Guide screens. No
    models of its own: content.py is the only source of truth, and every
    text field is authored in both languages (see content.py's docstring for
    the exact shape)."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.seller_guide"
    label = "seller_guide"
