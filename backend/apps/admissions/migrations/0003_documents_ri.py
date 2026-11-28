from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("admissions", "0002_tracking_token"),
    ]

    operations = [
        migrations.AddField(
            model_name="admissionapplication",
            name="documents",
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.AddField(
            model_name="admissionapplication",
            name="ri_checklist",
            field=models.JSONField(blank=True, default=dict),
        ),
        migrations.AddField(
            model_name="admissionapplication",
            name="reminder_sent_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
