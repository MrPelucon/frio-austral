"""Incidencias con estados y acciones históricas."""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q, F
from django.utils import timezone
from common.models import AuditedModel, AppendOnlyModel, ProtectedHistoryQuerySet


class Incident(AuditedModel):
    class Status(models.TextChoices):
        PENDING = "PENDIENTE", "Pendiente"
        ATTENDING = "EN_ATENCION", "En atención"
        RESOLVED = "RESUELTA", "Resuelta"

    class Severity(models.TextChoices):
        CRITICAL = "CRITICA", "Crítica"
        LOSS = "RIESGO_PERDIDA", "Riesgo de pérdida"

    route = models.ForeignKey("tracker.Route", on_delete=models.PROTECT, related_name="incidents")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    severity = models.CharField(max_length=15, choices=Severity.choices, default=Severity.CRITICAL)
    started_at = models.DateTimeField()
    recovered_at = models.DateTimeField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="resolved_incidents")
    active_slot = models.PositiveSmallIntegerField(default=1, null=True, editable=False)
    objects = ProtectedHistoryQuerySet.as_manager()

    class Meta:
        ordering = ["-started_at"]
        constraints = [
            models.UniqueConstraint(fields=["route", "active_slot"], name="uq_route_active_incident"),
            models.CheckConstraint(condition=Q(status__in=["PENDIENTE", "EN_ATENCION"], active_slot=1, active_slot__isnull=False, resolved_at__isnull=True, resolved_by__isnull=True) | Q(status="RESUELTA", active_slot__isnull=True, recovered_at__isnull=False, resolved_at__isnull=False, resolved_by__isnull=False), name="ck_incident_state"),
            models.CheckConstraint(condition=Q(recovered_at__isnull=True) | Q(recovered_at__gt=F("started_at")), name="ck_incident_recovery"),
            models.CheckConstraint(condition=Q(resolved_at__isnull=True) | Q(recovered_at__isnull=False, resolved_at__gte=F("recovered_at")), name="ck_incident_resolution"),
        ]

    def clean(self):
        super().clean()
        if any(timezone.is_naive(value) for value in (self.started_at, self.recovered_at, self.resolved_at) if value is not None):
            raise ValidationError("Las fechas deben incluir zona horaria.")
        if self.recovered_at and self.started_at and self.recovered_at <= self.started_at:
            raise ValidationError({"recovered_at": "La recuperación debe ser posterior al inicio."})
        if self.status == self.Status.RESOLVED:
            if not (self.recovered_at and self.resolved_at and self.resolved_by_id):
                raise ValidationError("La resolución exige recuperación, fecha y responsable.")
            if self.resolved_at < self.recovered_at:
                raise ValidationError("La resolución no puede preceder a la recuperación.")
            if not self.pk or not self.actions.filter(kind="ACCION_CORRECTIVA").exists():
                raise ValidationError("Se requiere una acción correctiva registrada.")
            from tracker.thermal import recovery_timestamp
            if recovery_timestamp(self.route, self.started_at, now=self.resolved_at) != self.recovered_at:
                raise ValidationError("La última medición debe acreditar recuperación del rango normal.")
        elif self.resolved_at or self.resolved_by_id:
            raise ValidationError("Solo una incidencia resuelta puede tener datos de cierre.")

    def save(self, *args, **kwargs):
        if self._state.adding:
            if self.status != self.Status.PENDING:
                raise ValidationError("Una incidencia debe comenzar pendiente.")
        else:
            previous = type(self).objects.get(pk=self.pk)
            if previous.status == self.Status.RESOLVED:
                raise ValidationError("La incidencia resuelta es inmutable.")
            if (self.route_id, self.started_at) != (previous.route_id, previous.started_at):
                raise ValidationError("No se pueden modificar los antecedentes de origen.")
            allowed = {
                self.Status.PENDING: {self.Status.PENDING, self.Status.ATTENDING},
                self.Status.ATTENDING: {self.Status.ATTENDING, self.Status.RESOLVED},
            }
            if self.status not in allowed[previous.status]:
                raise ValidationError("Transición de estado no permitida.")
            if previous.severity == self.Severity.LOSS and self.severity != previous.severity:
                raise ValidationError("No se puede disminuir la gravedad histórica.")
        self.active_slot = None if self.status == self.Status.RESOLVED else 1
        self.full_clean(validate_unique=False, validate_constraints=False)
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = set(kwargs["update_fields"]) | {"active_slot"}
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Las incidencias no pueden eliminarse.")


class CorrectiveAction(AppendOnlyModel):
    class Kind(models.TextChoices):
        OBSERVATION = "OBSERVACION", "Observación"
        ACTION = "ACCION_CORRECTIVA", "Acción correctiva"

    incident = models.ForeignKey(Incident, on_delete=models.PROTECT, related_name="actions")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    kind = models.CharField(max_length=18, choices=Kind.choices, default=Kind.ACTION)
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def clean(self):
        super().clean()
        if not self.description or not self.description.strip():
            raise ValidationError({"description": "Indique una acción u observación."})
        if self.incident_id and self.incident.status == Incident.Status.RESOLVED:
            raise ValidationError("No se pueden registrar acciones en una incidencia resuelta.")
