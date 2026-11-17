"""Evaluación de continuidad térmica para una ruta. Reutiliza reglas del Módulo B."""
import logging
from datetime import timedelta
from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from .models import TemperatureReading, ThermalAlert

LIMITS = (("ALERTA_CRITICA", -15.0), ("RUPTURA_CADENA", -12.0))
MAX_GAP_SECONDS = 600
MIN_DURATION_SECONDS = 900
logger = logging.getLogger(__name__)


def evaluate_route(route):
    """Más de 15 min, muestras separadas <=10 min, sin duplicar alertas.
    Se aplica a lecturas recibidas; datos fuera de orden podrían exigir reproceso completo en producción.
    """
    rows = list(TemperatureReading.objects.filter(route=route).order_by("recorded_at", "id"))
    if not rows:
        return "SIN_DATOS", []
    current = rows[-1]
    state = "NORMAL" if current.temperature_c <= -15 else "PRECAUCION"
    if current.temperature_c > -12:
        state = "RIESGO_RUPTURA"
    emitted = []
    for kind, limit in LIMITS:
        if current.temperature_c <= limit:
            continue
        start = current
        last = current
        for item in reversed(rows[:-1]):
            gap = (last.recorded_at - item.recorded_at).total_seconds()
            if item.temperature_c <= limit or gap > MAX_GAP_SECONDS or gap <= 0:
                break
            start = item
            last = item
        if (current.recorded_at - start.recorded_at).total_seconds() > MIN_DURATION_SECONDS:
            alert, created = ThermalAlert.objects.get_or_create(
                route=route, kind=kind, started_at=start.recorded_at,
                defaults={"detected_at": current.recorded_at},
            )
            if created:
                emitted.append(alert)
            state = "CADENA_ROTA" if kind == "RUPTURA_CADENA" else "ALERTA_CRITICA"
    return state, emitted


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
