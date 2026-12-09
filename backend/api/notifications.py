"""Centro de avisos de solo lectura; no crea alertas ni incidencias."""
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView
from accounts.permissions import allowed, visible_routes
from monitoring.availability import monitoring_gaps, active_monitoring_routes
from monitoring.models import Sensor, SensorAssignment
from tracker.models import Route, ThermalAlert, Truck
from .permissions import BusinessPermission


class NotificationView(APIView):
    permission_classes = [BusinessPermission]
    permission_map = {"GET": ("view_fleet", "view_all_routes", "view_own_routes")}

    def get(self, request):
        user = request.user
        now = timezone.now()
        routes = visible_routes(user, Route.objects.all())
        alerts = ThermalAlert.objects.filter(
            route__in=routes, incident__active_slot=1, recovered_at__isnull=True
        ).select_related("route__truck", "assignment__sensor").order_by("-detected_at", "-pk")
        items = []
        for alert in alerts:
            truck = alert.route.truck
            is_loss = alert.kind == ThermalAlert.Kind.BREAK
            sensor = alert.assignment.sensor.code if alert.assignment_id else None
            items.append({
                "id": "thermal:" + str(alert.pk),
                "severity": "critical",
                "kind": alert.kind,
                "title": "Riesgo de ruptura de cadena de frío" if is_loss else "Alerta térmica crítica",
                "message": f"{truck.code}: condición térmica confirmada en {alert.route.code}."
                           + (f" Sensor {sensor}." if sensor else ""),
                "truck": truck.pk, "truck_code": truck.code,
                "incident": alert.incident_id, "occurred_at": alert.detected_at,
                "destination": "alerts",
            })

        # La falta de datos es informativa, no un ThermalAlert.
        for gap in monitoring_gaps(user, now=now):
            items.append({
                "id": "monitoring:" + str(gap["truck"]),
                "severity": "info", "kind": "SIN_MONITOREO",
                "title": "Vehículo sin monitoreo",
                "message": gap["truck_code"] + ": " + gap["detail"],
                "truck": gap["truck"], "truck_code": gap["truck_code"],
                "occurred_at": None, "destination": "monitor",
            })

        # Un sensor deshabilitado o en mantenimiento puede afectar al servicio
        # aunque otro sensor del mismo camión siga entregando mediciones.
        trucks = Truck.objects.filter(is_active=True)
        if not (allowed(user, "view_fleet") or allowed(user, "view_all_routes")):
            own_routes = visible_routes(user, active_monitoring_routes(now).filter(
                date=timezone.localdate(now)))
            trucks = trucks.filter(pk__in=own_routes.values("truck_id"))
        inactive = SensorAssignment.objects.filter(
            truck__in=trucks, ended_at__isnull=True, started_at__lte=now,
        ).exclude(sensor__status=Sensor.Status.ACTIVE).select_related("sensor", "truck").order_by("truck__code", "sensor__code")
        for assignment in inactive:
            sensor, truck = assignment.sensor, assignment.truck
            items.append({
                "id": f"sensor:{assignment.pk}:{sensor.status}",
                "severity": "warning", "kind": sensor.status,
                "title": "Sensor en mantenimiento" if sensor.status == Sensor.Status.MAINTENANCE else "Sensor inactivo",
                "message": f"{truck.code}: {sensor.code}. Revise la disponibilidad del equipo.",
                "truck": truck.pk, "truck_code": truck.code,
                "occurred_at": None, "destination": "monitor",
            })

        response = Response({"checked_at": now, "items": items})
        response["Cache-Control"] = "no-store"
        return response
