import uuid

import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="AuditEvent",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("user_id", models.BigIntegerField(blank=True, db_index=True, null=True)),
                ("actor_id", models.BigIntegerField(blank=True, null=True)),
                (
                    "action",
                    models.CharField(
                        choices=[
                            ("consent_given", "Consent given"),
                            ("login", "Login"),
                            ("slip_delete", "Salary slip deleted"),
                            ("export", "Export"),
                            ("delete_all", "Delete all data"),
                            ("account_delete", "Account deleted"),
                            ("admin_view", "Admin viewed user data"),
                        ],
                        max_length=20,
                    ),
                ),
                ("object_type", models.CharField(blank=True, max_length=40)),
                ("object_id", models.CharField(blank=True, max_length=40)),
                (
                    "at",
                    models.DateTimeField(db_index=True, default=django.utils.timezone.now),
                ),
                ("ip_hash", models.CharField(blank=True, max_length=64)),
            ],
            options={"ordering": ["-at"]},
        ),
    ]
