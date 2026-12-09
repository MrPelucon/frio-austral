"""Motor térmico central: continuidad por sensor, incidencia única por ruta."""
import logging
from collections import defaultdict
from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from friotrack.thermal_rules import evaluate_samples, route_episodes, STATE_RANK, fresh_sample, recovery_from_latest
from incidents.models import Incident
from incidents.services import open_incident
from .models import Route, TemperatureReading, ThermalAlert

logger = logging.getLogger(__name__)


def route_samples(route, after=None):
    queryset = TemperatureReading.objects.filter(route=route)
    if after is not None:
        queryset = queryset.filter(recorded_at__gt=after)
    streams = defaultdict(list)
    for assignment, stamp, temp in queryset.values_list("assignment_id", "recorded_at", "temperature_c").order_by("recorded_at", "id"):
        streams[assignment].append((stamp, temp))
    # Cuando existen mediciones identificadas, no se mezcla el canal LEGACY con sensores.
    if any(key is not None for key in streams):
        streams.pop(None, None)
    return streams


def active_assignments(route, now=None):
    now = now or timezone.now()
    return set(route.truck.sensor_assignments.filter(ended_at__isnull=True,
        started_at__lte=now, sensor__status="ACTIVO").values_list("pk", flat=True))


def latest_active_samples(route, now=None):
    """Una fila por sensor vigente, sin cargar el historial completo en cada GET."""
    now = now or timezone.now()
    ids = active_assignments(route, now)
    latest = {}
    for key in ids:
        row = TemperatureReading.objects.filter(route=route, assignment_id=key,
            recorded_at__lte=now).order_by("-recorded_at", "-id").values_list(
            "recorded_at", "temperature_c").first()
        if row:
            latest[key] = row
    return ids, latest


def current_route_state(route, now=None):
    now = now or timezone.now()
    kinds = set(ThermalAlert.objects.filter(route=route, incident__active_slot=1,
        recovered_at__isnull=True).values_list("kind", flat=True))
    # Una desconexión no elimina una emergencia previamente confirmada.
    if "RUPTURA_CADENA" in kinds:
        return "CADENA_ROTA"
    if "ALERTA_CRITICA" in kinds:
        return "ALERTA_CRITICA"
    ids, latest = latest_active_samples(route, now)
    if not ids or not route.truck.is_active:
        return "SIN_DATOS"
    states = [evaluate_samples([latest[key]])[0] if key in latest and
              fresh_sample(latest[key][0], now) else "SIN_DATOS" for key in ids]
    state = max(states, key=STATE_RANK.get, default="SIN_DATOS")
    return "SIN_DATOS" if state == "NORMAL" and "SIN_DATOS" in states else state


def recovery_timestamp(route, started_at, now=None):
    """No se autoriza cierre con datos LEGACY, futuros o desactualizados."""
    now = now or timezone.now()
    if not route.truck.is_active:
        return None
    ids, latest = latest_active_samples(route, now)
    most_recent_alert = ThermalAlert.objects.filter(route=route, incident__active_slot=1).order_by(
        "-detected_at").values_list("detected_at", flat=True).first()
    boundary = max(started_at, most_recent_alert) if most_recent_alert else started_at
    return recovery_from_latest(latest, ids, boundary, now)


@transaction.atomic
def evaluate_route(route):
    """Alerta por nivel y anomalía, no por cada lectura; GET nunca escribe."""
    route = Route.objects.select_for_update().get(pk=route.pk)
    last_closed = Incident.objects.filter(route=route, status=Incident.Status.RESOLVED).order_by("-recovered_at").first()
    after = last_closed.recovered_at if last_closed else None
    streams = route_samples(route, after)
    streams.pop(None, None)  # LEGACY permanece en historial, no genera alertas nuevas.
    emitted = []
    required = active_assignments(route) or set(streams)
    episodes = route_episodes(streams, required_streams=required)
    for events, recovered in episodes:
        severity = Incident.Severity.LOSS if any(kind == "RUPTURA_CADENA" for kind, *_ in events) else Incident.Severity.CRITICAL
        incident = open_incident(route_id=route.pk, started_at=min(event[1] for event in events), severity=severity)
        for kind, start, detected, assignment_id in events:
            # Busca la misma ventana térmica aunque una lectura tardía adelante el inicio.
            candidates = ThermalAlert.objects.filter(route=route, kind=kind).exclude(incident__status=Incident.Status.RESOLVED)
            existing = candidates.filter(detected_at__gte=start)
            if recovered is not None:
                existing = existing.filter(started_at__lt=recovered)
            alert = existing.filter(Q(recovered_at__isnull=True) | Q(recovered_at__gt=start)).order_by("detected_at").first()
            if alert is None:
                alert, created = ThermalAlert.objects.get_or_create(route=route, kind=kind, started_at=start,
                    defaults={"detected_at": detected, "incident": incident, "assignment_id": assignment_id,
                              "recovered_at": recovered})
                if created:
                    emitted.append(alert)
            if alert.incident_id is None:
                alert.incident = incident
                alert.save(update_fields=["incident"])
            if recovered and alert.recovered_at is None and recovered > alert.detected_at:
                alert.recovered_at = recovered
                alert.save(update_fields=["recovered_at"])
        # Si otra serie se recuperó pero este episodio no tiene nuevo nivel, se
        # cierra por la recuperación global comprobada, sin editar fechas de detección.
    active = Incident.objects.filter(route=route, active_slot=1).first()
    if active:
        recovered = recovery_timestamp(route, active.started_at)
        if recovered is not None:
            for alert in ThermalAlert.objects.filter(incident=active, recovered_at__isnull=True, detected_at__lt=recovered):
                alert.recovered_at = recovered
                alert.save(update_fields=["recovered_at"])
    return current_route_state(route), emitted


def notify_alert(alert):
    """Envía correo; conserva pendiente ante error para un reintento posterior.

    Con backend de consola se registra como entrega al backend demo,
    NO como recepción por destinatario real.
    """
    if alert.notified_at:
        return True
    try:
        sent = send_mail(
            f"[FRÍO-AUSTRAL] Emergencia {alert.kind} — {alert.route.code}",
            f"Ruta {alert.route.code}; inicio {alert.started_at.isoformat()}; "
            f"detección {alert.detected_at.isoformat()}. "
            "Revisar lectura térmica y despachar apoyo si corresponde. Correo de prototipo.",
            settings.DEFAULT_FROM_EMAIL, [settings.OPERATIONS_EMAIL], fail_silently=False,
        )
    except Exception:
        logger.exception("Fallo de correo de alerta %s, queda pendiente", alert.pk)
        return False
    if sent < 1:
        logger.error("El backend de correo no aceptó alerta %s", alert.pk)
        return False
    alert.notified_at = timezone.now()
    alert.save(update_fields=["notified_at"])
    return True
