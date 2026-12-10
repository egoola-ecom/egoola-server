from django.apps import AppConfig


class AdminGuideConfig(AppConfig):
    """Serves egoola-server/docs/*.md feature guides to the Admin Panel's
    "Admin Guide" nav. No models of its own — the guide list is a static
    registry (see guides.py) and guide content is read straight from the
    docs/ files already in the repo."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.admin_guide"
    label = "admin_guide"
