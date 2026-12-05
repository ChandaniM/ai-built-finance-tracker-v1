from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("privacy", "0002_alter_auditevent_action")]

    operations = [
        migrations.AlterField(
            model_name="auditevent",
            name="action",
            field=models.CharField(
                choices=[
                    ("consent_given", "Consent given"),
                    ("login", "Login"),
                    ("slip_delete", "Salary slip deleted"),
                    ("export", "Export"),
                    ("delete_all", "Delete all data"),
                    ("account_delete", "Account deleted"),
                    ("admin_view", "Admin viewed user data"),
                    ("profile_edit", "Profile details edited"),
                    ("category_change", "Category changed"),
                ],
                max_length=20,
            ),
        ),
    ]
