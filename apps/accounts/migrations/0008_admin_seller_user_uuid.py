"""
Adds a `uuid` field to Admin/Seller/User — nullable+no-unique first, backfilled
per row, then locked to unique+non-null. A single AddField with a callable
default + unique=True would give every existing row the SAME value (Postgres
evaluates the column default once, not per row) and fail the unique index —
confirmed the hard way against this dev database before switching to this
three-step form.
"""
import uuid

from django.db import migrations, models


def backfill_uuids(apps, schema_editor):
    for model_name in ("Admin", "Seller", "User"):
        model = apps.get_model("accounts", model_name)
        for obj in model.objects.all().only("pk").iterator():
            model.objects.filter(pk=obj.pk).update(uuid=uuid.uuid4())


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0007_seller_was_ever_verified"),
    ]

    operations = [
        migrations.AddField(
            model_name="admin", name="uuid", field=models.UUIDField(null=True, editable=False),
        ),
        migrations.AddField(
            model_name="seller", name="uuid", field=models.UUIDField(null=True, editable=False),
        ),
        migrations.AddField(
            model_name="user", name="uuid", field=models.UUIDField(null=True, editable=False),
        ),
        migrations.RunPython(backfill_uuids, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="admin", name="uuid",
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True),
        ),
        migrations.AlterField(
            model_name="seller", name="uuid",
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True),
        ),
        migrations.AlterField(
            model_name="user", name="uuid",
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True),
        ),
    ]
