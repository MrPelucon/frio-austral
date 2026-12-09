"""Estado de disponibilidad calculado al consultar, no alertas térmicas."""
from collections import defaultdict
from datetime import timedelta
from django.db.models import Max, OuterRef, Subquery, Q
from django.utils import timezone
from accounts.permissions import allowed, visible_routes
from friotrack.thermal_rules import MAX_GAP_SECONDS
from tracker.models import Route, Truck, TemperatureReading
from .models import Sensor, SensorAssignment


def active_monitoring_routes(now):
    return Route.objects.filter(is_active=True, date__lte=timezone.localdate(now),
                                ended_at__isnull=True).filter(Q(started_at__isnull=True) | Q(started_at__lte=now))


def monitoring_gaps(user, *, now=None, truck_id=None):
    """Una brecha de monitoreo por camión habilitado, sin crear alertas."""
    now = now or timezone.now()
    routes = active_monitoring_routes(now)
    trucks = Truck.objects.filter(is_active=True)
    if not any(allowed(user, code) for code in ("view_fleet", "view_all_routes", "manage_fleet", "manage_monitoring")):
        routes = visible_routes(user, routes.filter(date=timezone.localdate(now)))
        trucks = trucks.filter(pk__in=routes.values("truck_id"))
    if truck_id is not None:
        trucks = trucks.filter(pk=truck_id)
    current = routes.filter(truck_id=OuterRef("pk")).order_by("-date", "-pk")
    fleet = list(trucks.annotate(route_id=Subquery(current.values("pk")[:1]))
                 .values("pk", "code", "branch_id", "route_id").order_by("code"))
    assignments = list(SensorAssignment.objects.filter(
        truck_id__in=[truck["pk"] for truck in fleet], ended_at__isnull=True,
        started_at__lte=now, sensor__status=Sensor.Status.ACTIVE
    ).values("pk", "truck_id", "sensor_id", "sensor__code"))
    by_truck = defaultdict(list)
    for assignment in assignments:
        by_truck[assignment["truck_id"]].append(assignment)
    # Solo se necesita el máximo por pareja asignación/ruta, no todo el histórico.
    latest = {
        (row["assignment_id"], row["route_id"]): row["last_at"]
        for row in TemperatureReading.objects.filter(
            assignment_id__in=[a["pk"] for a in assignments],
            route_id__in=[truck["route_id"] for truck in fleet if truck["route_id"]],
            recorded_at__lte=now,
        ).order_by().values("assignment_id", "route_id").annotate(last_at=Max("recorded_at"))
    }
    cutoff = now - timedelta(seconds=MAX_GAP_SECONDS)
    gaps = []
    for truck in fleet:
        sensors = by_truck[truck["pk"]]
        missing = []
        reasons = []
        if not sensors:
            reasons.append("Sin sensor activo asignado.")
        if truck["route_id"] is None:
            reasons.append("Sin ruta activa para registrar mediciones.")
        if sensors and truck["route_id"] is not None:
            for assignment in sensors:
                stamp = latest.get((assignment["pk"], truck["route_id"]))
                if stamp is None or stamp < cutoff:
                    missing.append(assignment)
                    label = assignment["sensor__code"]
                    reasons.append(label + (": sin lecturas." if stamp is None else ": lectura desactualizada."))
        if not reasons:
            continue
        timestamps = [latest.get((a["pk"], truck["route_id"])) for a in sensors]
        gaps.append({
            "truck": truck["pk"], "truck_code": truck["code"],
            "route": truck["route_id"],
            "checked_at": now, "last_reading_at": max((x for x in timestamps if x is not None), default=None),
            "detail": " ".join(reasons), "branch": truck["branch_id"],
            "sensor_ids": [a["sensor_id"] for a in (missing if truck["route_id"] is not None else sensors)],
        })
    return gaps
