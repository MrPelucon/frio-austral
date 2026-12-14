"""Indicadores calculados con datos persistidos, sin cifras de demostración fijas."""
from django.db.models import Count, OuterRef, Subquery
from django.utils import timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from api.permissions import BusinessPermission
from tracker.models import Truck, Route, TemperatureReading, ThermalAlert
from incidents.models import Incident
from monitoring.models import SensorAssignment
from tracker.thermal import current_route_state
from monitoring.availability import monitoring_gaps, active_monitoring_routes
from accounts.permissions import visible_routes
from friotrack.thermal_rules import STATE_RANK


class DashboardView(APIView):
    permission_classes = [BusinessPermission]
    permission_map = {"GET": ("view_fleet",)}

    def get(self, request):
        # La temperatura y el estado deben corresponder a la misma ruta activa.
        now = timezone.now()
        active_route = active_monitoring_routes(now).filter(truck_id=OuterRef("pk")).order_by("-date", "-pk")
        gaps = {row["truck"]: row for row in monitoring_gaps(request.user, now=now)}
        allowed_routes = visible_routes(request.user, Route.objects.all())
        trucks = list(Truck.objects.filter(is_active=True).select_related("branch").annotate(
            current_route=Subquery(active_route.values("pk")[:1]),
        ).order_by("code"))
        distribution = {state: 0 for state in STATE_RANK}
        branch_counts = list(Truck.objects.filter(is_active=True).values("branch_id", "branch__name").annotate(total=Count("pk")).order_by("branch_id"))
        fleet = []
        thermal_by_branch = {}
        route_ids = [truck.current_route for truck in trucks if truck.current_route]
        routes = Route.objects.select_related("driver", "truck").in_bulk(route_ids)
        for truck in trucks:
            route = routes.get(truck.current_route)
            latest = TemperatureReading.objects.filter(route=route).order_by("-recorded_at", "-received_at", "-id").first() if route else None
            state = current_route_state(route) if route else "SIN_DATOS"
            if truck.pk in gaps and state == "NORMAL":
                state = "SIN_DATOS"
            distribution[state] += 1
            branch_key = str(truck.branch_id) if truck.branch_id else "unassigned"
            group = thermal_by_branch.setdefault(branch_key, {"branch_id": truck.branch_id,
                "branch": truck.branch.name if truck.branch else "Sin sede", **{key: 0 for key in STATE_RANK}})
            group[state] += 1
            fleet.append({"id": truck.pk, "code": truck.code, "plate": truck.plate, "city": truck.city,
                          "branch": truck.branch.name if truck.branch else None, "state": truck.state,
                          "monitoring_ok": truck.pk not in gaps,
                          "thermal_state": state, "temperature_c": latest.temperature_c if latest else None,
                          "route_id": route.pk if route else None, "driver": route.driver.get_username() if route else None,
                          "driver_name": (route.driver.get_full_name() or route.driver.get_username()) if route else None,
                          "recorded_at": latest.recorded_at if latest else None, "latitude": truck.latitude, "longitude": truck.longitude})
        return Response({
            "vehicles_total": len(trucks),
            "vehicles_monitored": SensorAssignment.objects.filter(ended_at__isnull=True, sensor__status="ACTIVO",
                truck__is_active=True).values("truck_id").distinct().count(),
            "active_alerts": ThermalAlert.objects.filter(route__in=allowed_routes, incident__active_slot=1, recovered_at__isnull=True).count(),
            "vehicles_unmonitored": len(gaps),
            "active_incidents": Incident.objects.filter(route__in=allowed_routes, active_slot=1).count(),
            "resolved_incidents": Incident.objects.filter(route__in=allowed_routes, status=Incident.Status.RESOLVED).count(),
            "thermal_distribution": distribution,
            "vehicles_by_branch": branch_counts,
            "thermal_by_branch": list(thermal_by_branch.values()),
            "fleet": fleet,
        })
