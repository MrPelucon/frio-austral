from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("tracker", "0003_alert_incident")]
    operations = [
        migrations.AddField(model_name="thermalalert", name="assignment",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                related_name="alerts", to="monitoring.sensorassignment")),
        migrations.AddConstraint(model_name="thermalalert",
            constraint=models.UniqueConstraint(fields=["incident", "kind"], name="uq_incident_alert_kind")),
    ]
