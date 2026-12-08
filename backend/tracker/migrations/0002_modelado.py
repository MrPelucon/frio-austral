from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db.models import Q, F

 
def validate_history(apps, schema_editor):
    """Detener antes de alterar tablas tracker si existen datos incompatibles."""
    Reading = apps.get_model("tracker", "TemperatureReading")
    Alert = apps.get_model("tracker", "ThermalAlert")
    alias = schema_editor.connection.alias
    if Reading.objects.using(alias).filter(Q(temperature_c__lt=-100) | Q(temperature_c__gt=80)).exists():
        raise RuntimeError("Existen temperaturas históricas fuera de [-100, 80]. Revise y respalde los datos antes de migrar.")
    if Alert.objects.using(alias).filter(detected_at__lte=F("started_at")).exists():
        raise RuntimeError("Existen alertas históricas con fechas incoherentes. Revise y respalde los datos antes de migrar.")


class Migration(migrations.Migration):
    dependencies = [("tracker", "0001_initial"), ("fleet", "0001_initial"), ("monitoring", "0001_initial")]
    operations = [
        migrations.RunPython(validate_history, migrations.RunPython.noop),
        migrations.AddField(model_name="truck", name="created_at", field=models.DateTimeField(auto_now_add=True, default=django.utils.timezone.now), preserve_default=False),
        migrations.AddField(model_name="truck", name="updated_at", field=models.DateTimeField(auto_now=True, default=django.utils.timezone.now), preserve_default=False),
        migrations.AddField(model_name="route", name="created_at", field=models.DateTimeField(auto_now_add=True, default=django.utils.timezone.now), preserve_default=False),
        migrations.AddField(model_name="route", name="updated_at", field=models.DateTimeField(auto_now=True, default=django.utils.timezone.now), preserve_default=False),
        migrations.AddField(model_name="delivery", name="created_at", field=models.DateTimeField(auto_now_add=True, default=django.utils.timezone.now), preserve_default=False),
        migrations.AddField(model_name="delivery", name="updated_at", field=models.DateTimeField(auto_now=True, default=django.utils.timezone.now), preserve_default=False),
        migrations.AddField(model_name="thermalalert", name="created_at", field=models.DateTimeField(auto_now_add=True, default=django.utils.timezone.now), preserve_default=False),
        migrations.AddField(model_name="thermalalert", name="updated_at", field=models.DateTimeField(auto_now=True, default=django.utils.timezone.now), preserve_default=False),
        migrations.AddField(model_name="truck", name="branch", field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="trucks", to="fleet.branch")),
        migrations.AddField(model_name="truck", name="is_active", field=models.BooleanField(default=True)),
        migrations.AddField(model_name="route", name="started_at", field=models.DateTimeField(blank=True, null=True)),
        migrations.AddField(model_name="route", name="ended_at", field=models.DateTimeField(blank=True, null=True)),
        migrations.AddConstraint(model_name="route", constraint=models.CheckConstraint(condition=Q(ended_at__isnull=True) | Q(started_at__isnull=False, ended_at__gt=F("started_at")), name="ck_route_interval")),
        migrations.AlterField(model_name="delivery", name="route", field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="deliveries", to="tracker.route")),
        migrations.AddField(model_name="temperaturereading", name="assignment", field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="readings", to="monitoring.sensorassignment")),
        migrations.AddField(model_name="temperaturereading", name="source", field=models.CharField(choices=[("LEGACY", "Registro heredado sin sensor"), ("SIMULADA", "Lectura simulada con sensor"), ("SENSOR", "Lectura de sensor")], default="LEGACY", max_length=10)),
        migrations.AlterField(model_name="temperaturereading", name="temperature_c", field=models.FloatField(validators=[MinValueValidator(-100), MaxValueValidator(80)])),
        migrations.AddIndex(model_name="temperaturereading", index=models.Index(fields=["truck", "recorded_at"], name="ix_reading_truck_time")),
        migrations.AddConstraint(model_name="temperaturereading", constraint=models.CheckConstraint(condition=Q(temperature_c__gte=-100, temperature_c__lte=80), name="ck_reading_temperature")),
        migrations.AddConstraint(model_name="temperaturereading", constraint=models.CheckConstraint(condition=Q(source="LEGACY", assignment__isnull=True) | Q(source__in=["SIMULADA", "SENSOR"], assignment__isnull=False), name="ck_reading_source")),
        migrations.AddConstraint(model_name="temperaturereading", constraint=models.UniqueConstraint(fields=["assignment", "recorded_at"], name="uq_reading_assignment_time")),
        migrations.AddConstraint(model_name="thermalalert", constraint=models.CheckConstraint(condition=Q(detected_at__gt=F("started_at")), name="ck_alert_interval")),
    ]
