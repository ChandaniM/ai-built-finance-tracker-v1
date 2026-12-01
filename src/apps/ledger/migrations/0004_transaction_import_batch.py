import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("imports", "0001_initial"),
        ("ledger", "0003_transaction_category_restrict"),
    ]

    operations = [
        migrations.AddField(
            model_name="transaction",
            name="import_batch",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="+",
                to="imports.importbatch",
            ),
        ),
    ]
