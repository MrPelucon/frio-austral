"""Transiciones de dominio; los permisos por usuario se aplicarán en la fase 3."""
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from tracker.models import Route
from .models import Incident, CorrectiveAction


@transaction.atomic
def open_incident(*, route_id, started_at, severity=Incident.Severity.CRITICAL):
    # Serializa el alta por ruta; la restricción UNIQUE también impide duplicados.
    route = Route.objects.select_for_update().get(pk=route_id)
    incident = Incident.objects.select_for_update().filter(route=route, active_slot=1).first()
    if incident is None:
        return Incident.objects.create(route=route, started_at=started_at, severity=severity)
    if severity == Incident.Severity.LOSS and incident.severity != severity:
        incident.severity = severity
        incident.save(update_fields=["severity"])
    return incident


@transaction.atomic
def attend_incident(*, incident_id):
    incident = Incident.objects.select_for_update().get(pk=incident_id)
    if incident.status != Incident.Status.PENDING:
        raise ValidationError("Solo se puede iniciar la atención de una incidencia pendiente.")
    incident.status = Incident.Status.ATTENDING
    incident.save(update_fields=["status"])
    return incident


@transaction.atomic
def add_action(*, incident_id, actor, description, kind=CorrectiveAction.Kind.ACTION):
    incident = Incident.objects.select_for_update().get(pk=incident_id)
    return CorrectiveAction.objects.create(incident=incident, actor=actor, kind=kind, description=description)


@transaction.atomic
def resolve_incident(*, incident_id, actor):
    reference = Incident.objects.get(pk=incident_id)
    # Mismo orden de bloqueo que open_incident: ruta antes de incidencia.
    Route.objects.select_for_update().get(pk=reference.route_id)
    incident = Incident.objects.select_for_update().get(pk=incident_id)
    if incident.status != Incident.Status.ATTENDING:
        raise ValidationError("La incidencia debe estar en atención.")
    now = timezone.now()
    from tracker.thermal import recovery_timestamp
    recovered = recovery_timestamp(incident.route, incident.started_at, now=now)
    if recovered is None or recovered > now:
        raise ValidationError("Se requieren mediciones normales vigentes (máximo 10 minutos) de todos los sensores activos asignados.")
    incident.status = Incident.Status.RESOLVED
    incident.recovered_at = recovered
    incident.resolved_at = now
    incident.resolved_by = actor
    incident.save(update_fields=["status", "recovered_at", "resolved_at", "resolved_by"])
    return incident
