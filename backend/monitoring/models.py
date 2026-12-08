"""Sensores y sus asignaciones históricas. Compatible con MySQL 8.4."""
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q, F
from django.utils import timezone

from common.models import AuditedModel, ProtectedHistoryQuerySet


class Sensor(AuditedModel):
    class Status(models.TextChoices):
        ACTIVE = "ACTIVO", "Activo"
        INACTIVE = "INACTIVO", "Inactivo"
        MAINTENANCE = "MANTENIMIENTO", "En mantenimiento"

    code = models.CharField(max_length=40, unique=True)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.ACTIVE)
    description = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return self.code


class SensorAssignment(AuditedModel):
    sensor = models.ForeignKey(Sensor, on_delete=models.PROTECT, related_name="assignments")
    truck = models.ForeignKey("tracker.Truck", on_delete=models.PROTECT, related_name="sensor_assignments")
    started_at = models.DateTimeField()
    ended_at = models.DateTimeField(null=True, blank=True)
    # MySQL permite múltiples NULL en UNIQUE. Una sola fila abierta por sensor.
    active_slot = models.PositiveSmallIntegerField(default=1, null=True, editable=False)
    objects = ProtectedHistoryQuerySet.as_manager()

    class Meta:
        ordering = ["-started_at"]
        constraints = [
            models.UniqueConstraint(fields=["sensor", "active_slot"], name="uq_sensor_active_slot"),
            models.CheckConstraint(condition=Q(ended_at__isnull=True) | Q(ended_at__gt=F("started_at")), name="ck_sensor_interval"),
            models.CheckConstraint(condition=Q(ended_at__isnull=True, active_slot=1, active_slot__isnull=False) | Q(ended_at__isnull=False, active_slot__isnull=True), name="ck_sensor_active_slot"),
        ]
        indexes = [
            models.Index(fields=["sensor", "started_at"], name="ix_sensor_start"),
        ]

    def clean(self):
        super().clean()
        errors = {}
        if self.started_at and timezone.is_naive(self.started_at):
            errors["started_at"] = "La fecha debe incluir zona horaria."
        if self.ended_at and timezone.is_naive(self.ended_at):
            errors["ended_at"] = "La fecha debe incluir zona horaria."
        if not errors and self.started_at and self.ended_at and self.ended_at <= self.started_at:
            errors["ended_at"] = "El término debe ser posterior al inicio."
        if self.sensor_id and self.ended_at is None and self.sensor.status != Sensor.Status.ACTIVE:
            errors["sensor"] = "Solo se pueden asignar sensores activos."
        if self.truck_id and self.ended_at is None and not self.truck.is_active:
            errors["truck"] = "El camión está desactivado."
        if not errors and self.sensor_id and self.started_at:
            overlaps = type(self).objects.filter(sensor_id=self.sensor_id).exclude(pk=self.pk)
            overlaps = overlaps.filter(Q(ended_at__isnull=True) | Q(ended_at__gt=self.started_at))
            if self.ended_at:
                overlaps = overlaps.filter(started_at__lt=self.ended_at)
            if overlaps.exists():
                errors["sensor"] = "El sensor ya tiene una asignación en ese período."
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        if not self._state.adding:
            original = type(self).objects.get(pk=self.pk)
            if original.ended_at is not None:
                raise ValidationError("Una asignación cerrada es inmutable.")
            if (self.sensor_id, self.truck_id, self.started_at) != (original.sensor_id, original.truck_id, original.started_at):
                raise ValidationError("Cierre la asignación y cree una nueva; no altere sus antecedentes.")
            if self.ended_at and self.readings.filter(recorded_at__gte=self.ended_at).exists():
                raise ValidationError("El término no puede excluir lecturas ya registradas.")
        self.active_slot = 1 if self.ended_at is None else None
        self.full_clean(validate_unique=False, validate_constraints=False)
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = set(kwargs["update_fields"]) | {"active_slot", "ended_at"}
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Las asignaciones históricas se conservan.")

    def __str__(self):
        return f"{self.sensor} / {self.truck}"
