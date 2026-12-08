"""Ingesta offline compatible; UUID idempotente y autorización por fecha de captura."""
from datetime import datetime
from uuid import UUID
from django.core.exceptions import ValidationError, PermissionDenied
from django.db import transaction, IntegrityError
from django.db.models import Q
from django.utils import timezone
from friotrack.security import validate_temperature
from .models import TemperatureReading, Route, AuditEvent
from .thermal import evaluate_route, notify_alert
from accounts.permissions import can_operate_route, allowed
from monitoring.models import SensorAssignment, Sensor
from monitoring.services import register_reading


def get_driver_route(user, code):
    route = Route.objects.select_related("truck", "driver").filter(code=code, driver=user, is_active=True).first()
    if route is None or not can_operate_route(user, route):
        raise PermissionDenied("El conductor solo puede operar en su ruta asignada")
    return route


def captured_route(user, code, stamp):
    if not allowed(user, "operate_own_routes") or not allowed(user, "register_readings"):
        raise PermissionDenied("Registro de lecturas no autorizado")
    route = Route.objects.select_related("truck").filter(code=code, driver=user).first()
    if route is None or not route.truck.is_active:
        raise PermissionDenied("Ruta no autorizada")
    if timezone.is_naive(stamp) or stamp > timezone.now():
        raise ValidationError("Fecha de captura inválida")
    if route.started_at or route.ended_at:
        if (route.started_at and stamp < route.started_at) or (route.ended_at and stamp > route.ended_at):
            raise PermissionDenied("Captura fuera de la ruta")
    elif timezone.localdate(stamp) != route.date:
        raise PermissionDenied("Captura fuera del día asignado")
    if not route.is_active and not route.ended_at:
        raise PermissionDenied("Ruta cerrada sin intervalo verificable")
    return route


def select_assignment(route, stamp, sensor_code=None):
    qs = SensorAssignment.objects.filter(truck_id=route.truck_id, started_at__lte=stamp).filter(
        Q(ended_at__isnull=True) | Q(ended_at__gt=stamp))
    if sensor_code:
        qs = qs.filter(sensor__code=sensor_code)
    matches = list(qs[:2])
    if len(matches) > 1:
        raise ValidationError("Indique sensor_code: hay más de un sensor asignado.")
    if matches:
        return matches[0]
    if sensor_code or SensorAssignment.objects.filter(truck_id=route.truck_id).exists():
        raise ValidationError("No existe asignación válida para la captura.")
    # Compatibilidad con dispositivos anteriores sin catálogo: no inventar un sensor.
    return None


def ingest_reading(user, data):
    if not isinstance(data, dict):
        raise ValidationError("JSON inválido")
    try:
        uid = UUID(str(data["id"]))
        dt = datetime.fromisoformat(str(data["timestamp_utc"]).replace("Z", "+00:00"))
        route = captured_route(user, str(data["route_id"]), dt)
        if str(data["driver_id"]) != user.username or str(data["truck_id"]) != route.truck.code:
            raise PermissionDenied("Ruta, conductor o camión no corresponden")
        val = validate_temperature(data["temperature_c"])
        encrypted = data.get("gps_encrypted", "")
        sensor_code = data.get("sensor_code")
        if not isinstance(encrypted, str) or len(encrypted) > 2500:
            raise ValidationError("GPS cifrado inválido")
        if sensor_code is not None and (not isinstance(sensor_code, str) or not sensor_code or len(sensor_code) > 40):
            raise ValidationError("Identificador de sensor inválido")
    except (KeyError, TypeError, ValueError) as exc:
        raise ValidationError("Lectura inválida") from exc
    with transaction.atomic():
        existing = TemperatureReading.objects.filter(pk=uid).select_related("assignment__sensor").first()
        if existing:
            if (existing.driver_id != user.pk or existing.route_id != route.pk or existing.truck_id != route.truck_id
                    or existing.recorded_at != dt or existing.temperature_c != val or existing.gps_encrypted != encrypted
                    or (sensor_code and (not existing.assignment_id or existing.assignment.sensor.code != sensor_code))):
                raise PermissionDenied("UUID utilizado con contenido diferente")
            return {"ack": str(uid), "created": False}
        assignment = select_assignment(route, dt, sensor_code)
        try:
            with transaction.atomic():
                if assignment:
                    register_reading(assignment_id=assignment.pk, route_id=route.pk, recorded_at=dt,
                        temperature_c=val, source=TemperatureReading.Source.SIMULATED,
                        gps_encrypted=encrypted, reading_id=uid, historical=True, actor=user)
                else:
                    route = Route.objects.select_for_update().get(pk=route.pk)
                    captured_route(user, route.code, dt)
                    if route.driver_id != user.pk or route.truck.code != str(data["truck_id"]):
                        raise PermissionDenied("Ruta reasignada")
                    TemperatureReading.objects.create(id=uid, route=route, truck=route.truck, driver=user,
                        recorded_at=dt, temperature_c=val, gps_encrypted=encrypted)
                    _, alerts = evaluate_route(route)
                    for alert in alerts:
                        transaction.on_commit(lambda a=alert: notify_alert(a))
        except IntegrityError as exc:
            raise ValidationError("Lectura duplicada; reintente con el mismo UUID original.") from exc
    return {"ack": str(uid), "created": True}


def ingest_precalculated_alert(user, data):
    """El aviso local es evidencia no verificada; solo el servidor confirma alertas."""
    try:
        start = datetime.fromisoformat(str(data["started_at"]).replace("Z", "+00:00"))
        end = datetime.fromisoformat(str(data["detected_at"]).replace("Z", "+00:00"))
        route = captured_route(user, str(data["route_id"]), end)
        if str(data["driver_id"]) != user.username:
            raise PermissionDenied("Conductor no autorizado")
        kind = str(data["type"])
        if kind not in ("ALERTA_CRITICA", "RUPTURA_CADENA"):
            raise ValidationError("Tipo de alerta desconocido")
        if timezone.is_naive(start) or (end-start).total_seconds() <= 900:
            raise ValidationError("Intervalo de alerta inválido")
        captured_route(user, route.code, start)
        alert_id = UUID(str(data["id"]))
    except (KeyError, TypeError, ValueError) as exc:
        raise ValidationError("Alerta malformada") from exc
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
