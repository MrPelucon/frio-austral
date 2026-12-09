"""Tablas existentes de telemetría; el app_label tracker se conserva."""
import uuid
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.db.models import Q, F
from django.utils import timezone
from common.models import AuditedModel, AppendOnlyModel
from friotrack.security import validate_temperature
from .fleet import Truck
from .logistics import Route


class TemperatureReading(AppendOnlyModel):
    class Source(models.TextChoices):
        LEGACY = "LEGACY", "Registro heredado sin sensor"
        SIMULATED = "SIMULADA", "Lectura simulada con sensor"
        SENSOR = "SENSOR", "Lectura de sensor"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    route = models.ForeignKey(Route, related_name="readings", on_delete=models.PROTECT)
    truck = models.ForeignKey(Truck, related_name="readings", on_delete=models.PROTECT)
    driver = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    assignment = models.ForeignKey("monitoring.SensorAssignment", null=True, blank=True, on_delete=models.PROTECT, related_name="readings")
    source = models.CharField(max_length=10, choices=Source.choices, default=Source.LEGACY)
    recorded_at = models.DateTimeField()
    received_at = models.DateTimeField(auto_now_add=True)
    temperature_c = models.FloatField(validators=[MinValueValidator(-100), MaxValueValidator(80)])
    gps_encrypted = models.TextField(blank=True, default="")

    class Meta:
        indexes = [
            models.Index(fields=["route", "recorded_at"], name="tracker_temp_route_9d7a6a_idx"),
            models.Index(fields=["truck", "recorded_at"], name="ix_reading_truck_time"),
        ]
        ordering = ["recorded_at"]
        constraints = [
            models.CheckConstraint(condition=Q(temperature_c__gte=-100, temperature_c__lte=80), name="ck_reading_temperature"),
            models.CheckConstraint(condition=Q(source="LEGACY", assignment__isnull=True) | Q(source__in=["SIMULADA", "SENSOR"], assignment__isnull=False), name="ck_reading_source"),
            models.UniqueConstraint(fields=["assignment", "recorded_at"], name="uq_reading_assignment_time"),
        ]

    def clean(self):
        super().clean()
        errors = {}
        try:
            validate_temperature(self.temperature_c)
        except ValueError as exc:
            errors["temperature_c"] = str(exc)
        if self.recorded_at and timezone.is_naive(self.recorded_at):
            errors["recorded_at"] = "La fecha debe incluir zona horaria."
        if self.route_id and (self.truck_id != self.route.truck_id or self.driver_id != self.route.driver_id):
            errors["route"] = "La ruta, el camión y el conductor deben corresponder."
        if self.source == self.Source.LEGACY:
            if self.assignment_id:
                errors["assignment"] = "Una lectura heredada no puede atribuirse a un sensor."
        elif not self.assignment_id:
            errors["assignment"] = "La lectura requiere una asignación de sensor."
        elif self.recorded_at and not timezone.is_naive(self.recorded_at):
            assignment = self.assignment
            if assignment.truck_id != self.truck_id:
                errors["assignment"] = "El sensor no pertenece al camión."
            elif not (assignment.started_at <= self.recorded_at and (assignment.ended_at is None or self.recorded_at < assignment.ended_at)):
                errors["recorded_at"] = "La medición está fuera del período de asignación."
            elif assignment.ended_at is None and assignment.sensor.status != "ACTIVO":
                errors["assignment"] = "El sensor no está activo."
            if self.route_id:
                if self.route.started_at and self.recorded_at < self.route.started_at:
                    errors["recorded_at"] = "La medición es anterior al inicio de la ruta."
                if self.route.ended_at and self.recorded_at > self.route.ended_at:
                    errors["recorded_at"] = "La medición es posterior al término de la ruta."
        if errors:
            raise ValidationError(errors)


class ThermalAlert(AuditedModel):
    class Kind(models.TextChoices):
        CRITICAL = "ALERTA_CRITICA", "Alerta crítica > -15 °C"
        BREAK = "RUPTURA_CADENA", "Riesgo ruptura > -12 °C"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    route = models.ForeignKey(Route, on_delete=models.PROTECT, related_name="alerts")
    incident = models.ForeignKey("incidents.Incident", on_delete=models.PROTECT, null=True, blank=True, related_name="alerts")
    assignment = models.ForeignKey("monitoring.SensorAssignment", on_delete=models.PROTECT, null=True, blank=True, related_name="alerts")
    kind = models.CharField(max_length=20, choices=Kind.choices)
    started_at = models.DateTimeField()
    detected_at = models.DateTimeField()
    notified_at = models.DateTimeField(null=True, blank=True)
    recovered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["route", "kind", "started_at"], name="uq_alert_interval"),
            models.CheckConstraint(condition=Q(detected_at__gt=F("started_at")), name="ck_alert_interval"),
            models.CheckConstraint(condition=Q(recovered_at__isnull=True) | Q(recovered_at__gt=F("detected_at")), name="ck_alert_recovery"),
        ]
        ordering = ["-detected_at"]

    def clean(self):
        super().clean()
        if self.started_at and self.detected_at:
            if timezone.is_naive(self.started_at) or timezone.is_naive(self.detected_at):
                raise ValidationError("Las fechas de la alerta deben incluir zona horaria.")
            if self.detected_at <= self.started_at:
                raise ValidationError({"detected_at": "La detección debe ser posterior al inicio."})
        if self.incident_id and self.incident.route_id != self.route_id:
            raise ValidationError({"incident": "La incidencia no pertenece a la ruta."})
