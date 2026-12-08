from django.db import migrations, models
import django.db.models.deletion
from django.db.models import Q, F


class Migration(migrations.Migration):
    initial = True
    dependencies = [("tracker", "0001_initial")]
    operations = [
        migrations.CreateModel(
            name="Sensor",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("code", models.CharField(max_length=40, unique=True)),
                ("status", models.CharField(choices=[("ACTIVO", "Activo"), ("INACTIVO", "Inactivo"), ("MANTENIMIENTO", "En mantenimiento")], default="ACTIVO", max_length=15)),
                ("description", models.CharField(blank=True, max_length=200)),
            ],
        ),
        migrations.CreateModel(
            name="SensorAssignment",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("started_at", models.DateTimeField()),
                ("ended_at", models.DateTimeField(blank=True, null=True)),
                ("active_slot", models.PositiveSmallIntegerField(default=1, editable=False, null=True)),
                ("sensor", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="assignments", to="monitoring.sensor")),
                ("truck", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="sensor_assignments", to="tracker.truck")),
            ],
            options={
                "ordering": ["-started_at"],
                "constraints": [
                    models.UniqueConstraint(fields=["sensor", "active_slot"], name="uq_sensor_active_slot"),
                    models.CheckConstraint(condition=Q(ended_at__isnull=True) | Q(ended_at__gt=F("started_at")), name="ck_sensor_interval"),
                    models.CheckConstraint(condition=Q(ended_at__isnull=True, active_slot=1, active_slot__isnull=False) | Q(ended_at__isnull=False, active_slot__isnull=True), name="ck_sensor_active_slot"),
                ],
                "indexes": [models.Index(fields=["sensor", "started_at"], name="ix_sensor_start")],
            },
        ),
    ]
