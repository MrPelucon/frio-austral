from django.db import migrations, models
import django.db.models.deletion
from django.conf import settings
from django.db.models import Q, F


class Migration(migrations.Migration):
    initial = True
    dependencies = [("tracker", "0002_modelado"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(
            name="Incident",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("status", models.CharField(choices=[("PENDIENTE", "Pendiente"), ("EN_ATENCION", "En atención"), ("RESUELTA", "Resuelta")], default="PENDIENTE", max_length=12)),
                ("severity", models.CharField(choices=[("CRITICA", "Crítica"), ("RIESGO_PERDIDA", "Riesgo de pérdida")], default="CRITICA", max_length=15)),
                ("started_at", models.DateTimeField()),
                ("recovered_at", models.DateTimeField(blank=True, null=True)),
                ("resolved_at", models.DateTimeField(blank=True, null=True)),
                ("active_slot", models.PositiveSmallIntegerField(default=1, editable=False, null=True)),
                ("route", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="incidents", to="tracker.route")),
                ("resolved_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="resolved_incidents", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "ordering": ["-started_at"],
                "constraints": [
                    models.UniqueConstraint(fields=["route", "active_slot"], name="uq_route_active_incident"),
                    models.CheckConstraint(condition=Q(status__in=["PENDIENTE", "EN_ATENCION"], active_slot=1, active_slot__isnull=False, resolved_at__isnull=True, resolved_by__isnull=True) | Q(status="RESUELTA", active_slot__isnull=True, recovered_at__isnull=False, resolved_at__isnull=False, resolved_by__isnull=False), name="ck_incident_state"),
                    models.CheckConstraint(condition=Q(recovered_at__isnull=True) | Q(recovered_at__gt=F("started_at")), name="ck_incident_recovery"),
                    models.CheckConstraint(condition=Q(resolved_at__isnull=True) | Q(recovered_at__isnull=False, resolved_at__gte=F("recovered_at")), name="ck_incident_resolution"),
                ],
            },
        ),
        migrations.CreateModel(
            name="CorrectiveAction",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("kind", models.CharField(choices=[("OBSERVACION", "Observación"), ("ACCION_CORRECTIVA", "Acción correctiva")], default="ACCION_CORRECTIVA", max_length=18)),
                ("description", models.TextField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("actor", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to=settings.AUTH_USER_MODEL)),
                ("incident", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="actions", to="incidents.incident")),
            ],
            options={"ordering": ["created_at"]},
        ),
    ]
