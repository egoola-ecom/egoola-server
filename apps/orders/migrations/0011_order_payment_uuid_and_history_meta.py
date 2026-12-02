"""
Adds a `uuid` field to Order/Payment (same three-step reasoning as
apps/accounts/migrations/0008_admin_seller_user_uuid.py — a single AddField
with a callable default + unique=True gives every existing row the same
value), plus `meta_data`/`notes` on PaymentStatusChangeHistory (plain nullable
fields, no backfill needed).
"""
import uuid

from django.db import migrations, models


def backfill_uuids(apps, schema_editor):
    for model_name in ("Order", "Payment"):
        model = apps.get_model("orders", model_name)
        for obj in model.objects.all().only("pk").iterator():
            model.objects.filter(pk=obj.pk).update(uuid=uuid.uuid4())


class Migration(migrations.Migration):

    dependencies = [
        ("orders", "0010_payment_gateway_bn_description_fields"),
    ]

    operations = [
        migrations.AddField(
            model_name="order", name="uuid", field=models.UUIDField(null=True, editable=False),
        ),
        migrations.AddField(
            model_name="payment", name="uuid", field=models.UUIDField(null=True, editable=False),
        ),
        migrations.RunPython(backfill_uuids, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="order", name="uuid",
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True),
        ),
        migrations.AlterField(
            model_name="payment", name="uuid",
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True),
        ),
        migrations.AddField(
            model_name="paymentstatuschangehistory", name="meta_data",
            field=models.JSONField(db_column="metaData", null=True, blank=True),
        ),
        migrations.AddField(
            model_name="paymentstatuschangehistory", name="notes",
            field=models.TextField(null=True, blank=True),
        ),
    ]
