"""Operaciones transaccionales para asignación y registro. La autorización se incorpora en fase 3."""
from django.core.exceptions import ValidationError, PermissionDenied
from django.db import transaction
from django.utils import timezone
from friotrack.security import validate_temperature
from tracker.models import Route, Truck, TemperatureReading, AuditEvent
from .models import Sensor, SensorAssignment


@transaction.atomic
def assign_sensor(*, sensor_id, truck_id, started_at=None):
    started_at = started_at or timezone.now()
    if timezone.is_naive(started_at) or started_at > timezone.now():
        raise ValidationError({"started_at": "Use una fecha válida, no futura y con zona horaria."})
    sensor = Sensor.objects.select_for_update().get(pk=sensor_id)
    truck = Truck.objects.select_for_update().get(pk=truck_id)
    return SensorAssignment.objects.create(sensor=sensor, truck=truck, started_at=started_at)


@transaction.atomic
def close_assignment(*, assignment_id, ended_at=None):
    ended_at = ended_at or timezone.now()
    if timezone.is_naive(ended_at) or ended_at > timezone.now():
        raise ValidationError({"ended_at": "Use una fecha válida, no futura y con zona horaria."})
    original = SensorAssignment.objects.get(pk=assignment_id)
    Sensor.objects.select_for_update().get(pk=original.sensor_id)
    assignment = SensorAssignment.objects.select_for_update().get(pk=assignment_id)
    assignment.ended_at = ended_at
    assignment.save(update_fields=["ended_at"])
    return assignment


@transaction.atomic
def change_sensor_assignment(*, sensor_id, truck_id, expected_assignment_id):
    """Cambio inmediato y atómico; una vista desactualizada no mueve otro vínculo."""
    sensor = Sensor.objects.select_for_update().get(pk=sensor_id)
    current = SensorAssignment.objects.select_for_update().filter(
        sensor=sensor, ended_at__isnull=True).first()
    if (current.pk if current else None) != expected_assignment_id:
        raise ValidationError("La asignación cambió. Actualice el registro y vuelva a intentarlo.")
    if current and current.truck_id == truck_id:
        return current
    if truck_id is not None:
        truck = Truck.objects.select_for_update().get(pk=truck_id)
        if not truck.is_active:
            raise ValidationError({"truck_id": "El camión está desactivado."})
        if sensor.status != Sensor.Status.ACTIVE:
            raise ValidationError({"sensor": "Habilite el dispositivo antes de asignarlo."})
    now = timezone.now()
    if current:
        close_assignment(assignment_id=current.pk, ended_at=now)
    if truck_id is not None:
        return assign_sensor(sensor_id=sensor.pk, truck_id=truck_id, started_at=now)
    return None


@transaction.atomic
def register_reading(*, assignment_id, route_id, recorded_at, temperature_c,
                     source=TemperatureReading.Source.SIMULATED, gps_encrypted="", reading_id=None, historical=False, actor=None):
    try:
        temperature = validate_temperature(temperature_c)
    except ValueError as exc:
        raise ValidationError({"temperature_c": str(exc)}) from exc
    if timezone.is_naive(recorded_at) or recorded_at > timezone.now():
        raise ValidationError({"recorded_at": "La medición requiere zona horaria y no puede estar en el futuro."})
    if source not in (TemperatureReading.Source.SIMULATED, TemperatureReading.Source.SENSOR):
        raise ValidationError({"source": "El registro nuevo requiere un origen con sensor."})
    reference = SensorAssignment.objects.get(pk=assignment_id)
    sensor = Sensor.objects.select_for_update().get(pk=reference.sensor_id)
    assignment = SensorAssignment.objects.select_for_update().get(pk=assignment_id)
    route = Route.objects.select_for_update().get(pk=route_id)
    if actor is not None:
        from accounts.permissions import allowed, can_operate_route
        if not allowed(actor, "register_readings"):
            raise PermissionDenied("Registro de lecturas no autorizado.")
        if historical:
            from tracker.services import captured_route
            checked = captured_route(actor, route.code, recorded_at)
            if checked.pk != route.pk:
                raise PermissionDenied("Ruta no autorizada.")
        elif not allowed(actor, "view_all_routes"):
            if not can_operate_route(actor, route) or (not route.started_at and timezone.localdate(recorded_at) != route.date):
                raise PermissionDenied("Ruta o fecha de captura no autorizada.")
    if sensor.status != Sensor.Status.ACTIVE or (not historical and assignment.ended_at is not None):
        raise ValidationError({"assignment": "La asignación y el sensor deben estar activos."})
    if not route.truck.is_active or (not historical and not route.is_active):
        raise ValidationError({"route": "La ruta y el vehículo deben estar activos."})
    options = {"id": reading_id} if reading_id is not None else {}
    reading = TemperatureReading.objects.create(
        assignment=assignment, route=route, truck_id=route.truck_id, driver_id=route.driver_id,
        source=source, recorded_at=recorded_at, temperature_c=temperature, gps_encrypted=gps_encrypted, **options,
    )
    from incidents.models import Incident
    # Las incidencias cerradas son inmutables. Una lectura tardía dentro de su
    # horizonte se conserva y queda registrada para revisión, sin reabrir el cierre.
    closed = Incident.objects.filter(route=route, status=Incident.Status.RESOLVED,
        recovered_at__gte=recorded_at).order_by("-recovered_at").first()
    if closed:
        AuditEvent.objects.create(actor=actor, action="LECTURA_TARDIA_TRAS_CIERRE",
            detail=f"Lectura {reading.pk}; ruta {route.pk}; incidencia {closed.pk}; revisar historial.")
    from tracker.thermal import evaluate_route, notify_alert
    _, alerts = evaluate_route(route)
    for alert in alerts:
        transaction.on_commit(lambda a=alert: notify_alert(a))
    return reading


@transaction.atomic
def simulate_samples(*, assignment_id, route_id, actor, pattern, samples, end_at):
    """Genera fechas pasadas separadas cinco minutos, todo o nada."""
    from datetime import timedelta
    values = {"normal": -20.0, "desviacion": -17.0, "critica": -14.0, "perdida": -11.0, "recuperacion": -20.0}
    if pattern not in values or not 1 <= samples <= 288:
        raise ValidationError("Patrón o cantidad inválidos.")
    if timezone.is_naive(end_at) or end_at > timezone.now():
        raise ValidationError("Fecha de término inválida.")
    stamps = [end_at - timedelta(minutes=5*i) for i in reversed(range(samples))]
    result = []
    for stamp in stamps:
        result.append(register_reading(assignment_id=assignment_id, route_id=route_id, actor=actor,
            recorded_at=stamp, temperature_c=values[pattern]))
    return result
