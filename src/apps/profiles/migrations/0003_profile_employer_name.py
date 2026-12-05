from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("profiles", "0002_profile")]

    operations = [
        migrations.AddField(
            model_name="profile",
            name="employer_name",
            field=models.CharField(blank=True, default="", max_length=100),
        ),
    ]
