"""Reglas de ingesta, idempotencia, certificado y adjuntos seguros."""
from datetime import datetime
from uuid import UUID
from django.core.exceptions import ValidationError, PermissionDenied
from django.db import transaction
from django.utils import timezone
from friotrack.security import validate_temperature
from .models import TemperatureReading, Route, ThermalAlert, AuditEvent
from .thermal import evaluate_route, notify_alert


def get_driver_route(user, code):
    route = Route.objects.select_related("truck", "driver").filter(code=code, driver=user, is_active=True).first()
    if route is None:
        raise PermissionDenied("El conductor solo puede operar en su ruta asignada")
    return route


def ingest_reading(user, data):
    if not isinstance(data, dict): raise ValidationError("JSON inválido")
    try:
        uuid_ = UUID(str(data["id"]))
        route = get_driver_route(user, str(data["route_id"]))
        if str(data["driver_id"]) != user.username or str(data["truck_id"]) != route.truck.code:
            raise PermissionDenied("Ruta, conductor o camión no corresponden")
        dt = datetime.fromisoformat(str(data["timestamp_utc"]).replace("Z", "+00:00"))
        if timezone.is_naive(dt): raise ValidationError("Timestamp sin zona horaria")
        val = validate_temperature(data["temperature_c"])
        encrypted = str(data.get("gps_encrypted", ""))
        if len(encrypted) > 2500: raise ValidationError("GPS cifrado demasiado largo")
    except (KeyError, TypeError, ValueError) as ex:
        raise ValidationError(f"Lectura inválida: {ex}") from ex
    with transaction.atomic():
        reading, created = TemperatureReading.objects.get_or_create(
            id=uuid_, defaults={"route": route, "truck": route.truck, "driver": user,
                               "recorded_at": dt, "temperature_c": val, "gps_encrypted": encrypted},
        )
        if not created and (
            reading.driver_id != user.pk or reading.route_id != route.pk or
            reading.truck_id != route.truck_id or reading.recorded_at != dt or
            reading.temperature_c != val or reading.gps_encrypted != encrypted
        ):
            raise PermissionDenied("UUID usado con contenido diferente (posible colisión o manipulación)")
        if created:
            # Si la ingesta se cae, el cliente no recibe ACK y reintentará.
            _, alerts = evaluate_route(route)
            for alert in alerts:
                transaction.on_commit(lambda a=alert: notify_alert(a))
    return {"ack": str(uuid_), "created": created}


def ingest_precalculated_alert(user, data):
    """Alertas locales son reportadas y validadas en servidor; no se confía en tipo arbitrario."""
    try:
        route = get_driver_route(user, str(data["route_id"]))
        if str(data["driver_id"]) != user.username:
            raise PermissionDenied("Conductor no autorizado")
        kind = str(data["type"])
        if kind not in ("ALERTA_CRITICA", "RUPTURA_CADENA"):
            raise ValidationError("Tipo de alerta desconocido")
        start = datetime.fromisoformat(str(data["started_at"]).replace("Z", "+00:00"))
        end = datetime.fromisoformat(str(data["detected_at"]).replace("Z", "+00:00"))
        if timezone.is_naive(start) or timezone.is_naive(end) or end <= start:
            raise ValidationError("Intervalo de alerta inválido")
        alert_id = UUID(str(data["id"]))
    except (KeyError, TypeError, ValueError) as ex:
        raise ValidationError("Alerta malformada") from ex
    # Se conserva aviso local como registro de auditoría, pero la alerta final depende de las lecturas confirmadas.
    AuditEvent.objects.get_or_create(action="ALERTA_LOCAL_RECIBIDA", detail=f"{alert_id} {route.code} {kind}", defaults={"actor": user})
    return {"ack": str(alert_id), "note": "pendiente de confirmación con lecturas térmicas"}


def validate_evidence(upload):
    if upload is None: raise ValidationError("Debe adjuntar la foto de la guía firmada")
    if upload.size > 3 * 1024 * 1024: raise ValidationError("Máximo 3 MB")
    pos = upload.tell()
    header = upload.read(12)
    upload.seek(pos)
    if not (header.startswith(b"\xff\xd8\xff") or header.startswith(b"\x89PNG\r\n\x1a\n")):
        raise ValidationError("Se permite únicamente fotografía JPEG o PNG")
