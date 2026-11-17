"""Migración inicial versionada del prototipo Frío-Austral Track.

No editar manualmente la base de datos: `python manage.py migrate` aplica el esquema.
"""
import uuid
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(
            name="Truck",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("code", models.CharField(max_length=24, unique=True)),
                ("plate", models.CharField(max_length=18, unique=True)),
                ("state", models.CharField(choices=[("BODEGA", "En bodega"), ("RUTA", "En ruta"), ("ENTREGADO", "Entregado conforme"), ("RECHAZADO", "Rechazado")], default="BODEGA", max_length=12)),
                ("city", models.CharField(max_length=80)),
                ("latitude", models.FloatField(blank=True, null=True)),
                ("longitude", models.FloatField(blank=True, null=True)),
            ],
        ),
        migrations.CreateModel(
            name="Route",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("code", models.CharField(max_length=30, unique=True)),
                ("name", models.CharField(max_length=120)),
                ("date", models.DateField(default=django.utils.timezone.localdate)),
                ("is_active", models.BooleanField(default=True)),
                ("driver", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="routes", to=settings.AUTH_USER_MODEL)),
                ("truck", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="routes", to="tracker.truck")),
            ],
        ),
        migrations.CreateModel(
            name="Delivery",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("client", models.CharField(max_length=130)),
                ("address", models.CharField(max_length=220)),
                ("description", models.CharField(blank=True, max_length=240)),
                ("client_email", models.EmailField(blank=True, max_length=254)),
                ("priority", models.PositiveSmallIntegerField(default=1)),
                ("state", models.CharField(choices=[("PENDIENTE", "Pendiente"), ("EN_RUTA", "En ruta"), ("ENTREGADO", "Entregado conforme"), ("RECHAZADO", "Rechazado")], default="PENDIENTE", max_length=12)),
                ("note", models.TextField(blank=True)),
                ("evidence", models.FileField(blank=True, upload_to="evidencias/")),
                ("completed_at", models.DateTimeField(blank=True, null=True)),
                ("route", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="deliveries", to="tracker.route")),
            ],
        ),
        migrations.CreateModel(
            name="TemperatureReading",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("recorded_at", models.DateTimeField()),
                ("received_at", models.DateTimeField(auto_now_add=True)),
                ("temperature_c", models.FloatField()),
                ("gps_encrypted", models.TextField(blank=True, default="")),
                ("driver", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to=settings.AUTH_USER_MODEL)),
                ("route", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="readings", to="tracker.route")),
                ("truck", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="readings", to="tracker.truck")),
            ],
            options={"ordering": ["recorded_at"]},
        ),
        migrations.CreateModel(
            name="ThermalAlert",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("kind", models.CharField(choices=[("ALERTA_CRITICA", "Alerta crítica > -15 °C"), ("RUPTURA_CADENA", "Riesgo ruptura > -12 °C")], max_length=20)),
                ("started_at", models.DateTimeField()),
                ("detected_at", models.DateTimeField()),
                ("notified_at", models.DateTimeField(blank=True, null=True)),
                ("route", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="alerts", to="tracker.route")),
            ],
            options={"ordering": ["-detected_at"]},
        ),
        migrations.CreateModel(
            name="DeviceToken",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("token_hash", models.CharField(max_length=64, unique=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("expires_at", models.DateTimeField()),
                ("active", models.BooleanField(default=True)),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name="AssistanceRequest",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("note", models.CharField(blank=True, max_length=300)),
                ("requested_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to=settings.AUTH_USER_MODEL)),
                ("route", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to="tracker.route")),
            ],
        ),
        migrations.CreateModel(
            name="AuditEvent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("action", models.CharField(max_length=90)),
                ("detail", models.CharField(blank=True, max_length=255)),
                ("recorded_at", models.DateTimeField(auto_now_add=True)),
                ("actor", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.AddIndex(model_name="temperaturereading", index=models.Index(fields=["route", "recorded_at"], name="tracker_temp_route_9d7a6a_idx")),
        migrations.AddConstraint(model_name="thermalalert", constraint=models.UniqueConstraint(fields=("route", "kind", "started_at"), name="uq_alert_interval")),
    ]
