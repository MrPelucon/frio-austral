"""Worker de demostración: reutiliza servicios y el motor de alertas."""
from django.core.exceptions import ValidationError, ObjectDoesNotExist
from django.db import IntegrityError
from django.db.models import Max
from django.utils import timezone
from friotrack.live_simulation import demo_vehicle, demo_sensor, sample, simulated_position
from tracker.models import Truck, TemperatureReading
from tracker.thermal import current_route_state
from .availability import active_monitoring_routes
from .models import SensorAssignment, Sensor
from .services import register_reading


class LiveFleet:
    def __init__(self, emit, *, selected=None, move=False):
        self.emit = emit
        self.selected = set(selected or [])
        self.move = move
        self.origins = {}

    def cycle(self, elapsed, *, now=None):
        now = now or timezone.now()
        totals = dict(vehicles=0, readings=0, offline=0, skipped=0, errors=0)
        trucks = Truck.objects.filter(is_active=True).order_by("code")
        if self.selected:
            trucks = trucks.filter(code__in=self.selected)
        trucks = [truck for truck in trucks if demo_vehicle(truck.code, truck.plate)]
        ids = [truck.pk for truck in trucks]
        routes = {}
        for route in active_monitoring_routes(now).filter(truck_id__in=ids).order_by("truck_id", "-date", "-pk"):
            routes.setdefault(route.truck_id, route)
        assignments = {}
        for row in SensorAssignment.objects.filter(truck_id__in=ids, ended_at__isnull=True,
                started_at__lte=now).select_related("sensor").order_by("pk"):
            assignments.setdefault(row.truck_id, []).append(row)
        physical = set(TemperatureReading.objects.filter(truck_id__in=ids,
            source=TemperatureReading.Source.SENSOR).values_list("assignment_id", flat=True).distinct())
        for truck in trucks:
            totals["vehicles"] += 1
            route = routes.get(truck.pk)
            sensors = assignments.get(truck.pk, [])
            if not route or not sensors:
                totals["skipped"] += 1
                self.emit("OMITIDO", truck.code, "-", "Sin ruta activa o asignación vigente")
                continue
            eligible = [row for row in sensors if demo_sensor(row.sensor.code) and row.pk not in physical]
            for row in sensors:
                if row not in eligible:
                    totals["skipped"] += 1
                    self.emit("OMITIDO", truck.code, row.sensor.code, "Sensor no demo o con capturas físicas")
            for row in eligible:
                if row.sensor.status != Sensor.Status.ACTIVE:
                    totals["skipped"] += 1
                    self.emit("OMITIDO", truck.code, row.sensor.code, "Sensor " + row.sensor.status)
                    continue
                phase, value = sample(truck.code, row.sensor.code, elapsed)
                if value is None:
                    totals["offline"] += 1
                    self.emit("SIN_SEÑAL", truck.code, row.sensor.code, "Desconexión simulada; no se registra lectura")
                    continue
                try:
                    last = row.readings.aggregate(last=Max("recorded_at"))["last"]
                    if last is not None and last >= now:
                        totals["skipped"] += 1
                        self.emit("OMITIDO", truck.code, row.sensor.code, "Ya existe una captura igual o posterior")
                        continue
                    reading = register_reading(assignment_id=row.pk, route_id=route.pk, recorded_at=now,
                        temperature_c=value, source=TemperatureReading.Source.SIMULATED)
                    totals["readings"] += 1
                    self.emit(phase, truck.code, row.sensor.code,
                        f"{reading.temperature_c:+.2f} °C | SIMULADA | guardada en BD")
                except (ValidationError, ObjectDoesNotExist, IntegrityError) as exc:
                    totals["errors"] += 1
                    self.emit("ERROR", truck.code, row.sensor.code, type(exc).__name__ + ": registro rechazado")
            active_alerts = route.alerts.filter(incident__active_slot=1, recovered_at__isnull=True).count()
            self.emit("ESTADO", truck.code, "-", f"Evaluación térmica: {current_route_state(route)} | alertas térmicas activas={active_alerts}")
            if self.move and eligible and len(eligible) == len(sensors) and truck.state == Truck.State.RUTA:
                origin = self.origins.setdefault(truck.pk, (truck.latitude, truck.longitude))
                position = simulated_position(*origin, truck.code, elapsed)
                if position:
                    changed = Truck.objects.filter(pk=truck.pk, is_active=True, state=Truck.State.RUTA,
                        latitude=truck.latitude, longitude=truck.longitude).update(
                            latitude=position[0], longitude=position[1], updated_at=timezone.now())
                    if changed:
                        self.emit("GPS_DEMO", truck.code, "-", f"{position[0]:.6f}, {position[1]:.6f}")
        return totals
