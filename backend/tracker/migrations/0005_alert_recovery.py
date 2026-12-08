from django.db import migrations, models
from django.db.models import Q, F


def backfill_closed(apps, schema_editor):
    Alert = apps.get_model("tracker", "ThermalAlert")
    # Usar valores concretos porque MySQL no permite referencias a joins en UPDATE ORM.
    for alert in Alert.objects.using(schema_editor.connection.alias).filter(
        incident__status="RESUELTA").select_related("incident").iterator():
        stamp = alert.incident.recovered_at
        if stamp and stamp > alert.detected_at:
            alert.recovered_at = stamp
            alert.save(update_fields=["recovered_at"])


class Migration(migrations.Migration):
    dependencies = [("tracker", "0004_alert_assignment")]
    operations = [
        migrations.RemoveConstraint(model_name="thermalalert", name="uq_incident_alert_kind"),
        migrations.AddField(model_name="thermalalert", name="recovered_at", field=models.DateTimeField(blank=True, null=True)),
        migrations.RunPython(backfill_closed, migrations.RunPython.noop),
        migrations.AddConstraint(model_name="thermalalert",
            constraint=models.CheckConstraint(condition=Q(recovered_at__isnull=True) | Q(recovered_at__gt=F("detected_at")), name="ck_alert_recovery")),
    ]
