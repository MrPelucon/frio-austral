from django.db import transaction
from django.db.models import OuterRef, Subquery
from datetime import timedelta
from friotrack.thermal_rules import MAX_GAP_SECONDS, preventive_warning
from django.utils import timezone
from rest_framework.decorators import action
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from rest_framework import serializers
from monitoring.availability import active_monitoring_routes, monitoring_gaps
from accounts.permissions import allowed, visible_routes
from api.permissions import BusinessPermission
from api.filters import apply_filters
from api.utils import domain_call
from tracker.models import Truck, Route, TemperatureReading, ThermalAlert
from incidents.models import Incident
from tracker.thermal import current_route_state
from monitoring.models import SensorAssignment
from .models import Branch
from .serializers import BranchSerializer, TruckSerializer

READ = ("view_fleet", "view_all_routes", "view_own_routes", "manage_fleet", "manage_monitoring")
WRITE = ("manage_fleet",)
PERMISSIONS = {"list": READ, "retrieve": READ, "create": WRITE, "update": WRITE, "partial_update": WRITE, "destroy": WRITE}


class CatalogViewSet(viewsets.ModelViewSet):
    permission_classes = [BusinessPermission]
    permission_map = PERMISSIONS
    http_method_names = ["get", "post", "patch", "put", "delete", "head", "options"]

    def perform_create(self, serializer):
        domain_call(serializer.save)

    def perform_update(self, serializer):
        domain_call(serializer.save)


class BranchViewSet(CatalogViewSet):
    serializer_class = BranchSerializer

    def get_queryset(self):
        qs = Branch.objects.order_by("code")
        if any(allowed(self.request.user, p) for p in ("view_all_routes", "view_fleet", "manage_fleet", "manage_monitoring")):
            return qs
        return qs.filter(trucks__routes__driver=self.request.user, trucks__routes__is_active=True,
                         trucks__routes__date=timezone.localdate()).distinct()

    @transaction.atomic
    def perform_update(self, serializer):
        branch = Branch.objects.select_for_update().get(pk=serializer.instance.pk)
        serializer.instance = branch
        if serializer.validated_data.get("is_active") is False and branch.trucks.filter(is_active=True).exists():
            raise ValidationError("Desactive primero los vehículos activos de la sede.")
        super().perform_update(serializer)

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        branch = Branch.objects.select_for_update().get(pk=self.get_object().pk)
        if branch.trucks.filter(is_active=True).exists():
            raise ValidationError("Desactive primero los vehículos activos de la sede.")
        branch.is_active = False
        branch.save(update_fields=["is_active"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class TruckViewSet(CatalogViewSet):
    serializer_class = TruckSerializer
    permission_map = {**PERMISSIONS, "thermal": READ}

    def get_queryset(self):
        now = timezone.now()
        routes = active_monitoring_routes(now)
        global_access = any(allowed(self.request.user, p) for p in ("view_all_routes", "view_fleet", "manage_fleet", "manage_monitoring"))
        if not global_access:
            routes = visible_routes(self.request.user, routes.filter(date=timezone.localdate()))
        current = routes.filter(truck_id=OuterRef("pk")).order_by("-date", "-pk")
        qs = Truck.objects.select_related("branch").annotate(current_route_id=Subquery(current.values("pk")[:1]),
            assigned_driver_id=Subquery(current.values("driver_id")[:1])).order_by("code")
        if not global_access:
            qs = qs.filter(pk__in=routes.values("truck_id"))
        if "is_active" in self.request.query_params:
            try:
                active = serializers.BooleanField().run_validation(self.request.query_params["is_active"])
            except serializers.ValidationError as exc:
                raise ValidationError({"is_active": exc.detail}) from exc
            qs = qs.filter(is_active=active)
        # El mismo criterio que el KPI: un camión activo por brecha de monitoreo.
        monitoring = self.request.query_params.get("monitoring")
        if monitoring is not None:
            if monitoring not in ("missing", "current"):
                raise ValidationError({"monitoring": "Use missing o current."})
            if self.action != "list":
                raise ValidationError({"monitoring": "Filtro disponible solo en el listado."})
            gaps = monitoring_gaps(self.request.user, now=now)
            self.monitoring_details = {row["truck"]: row["detail"] for row in gaps}
            qs = qs.filter(is_active=True)
            qs = qs.filter(pk__in=self.monitoring_details) if monitoring == "missing" else qs.exclude(pk__in=self.monitoring_details)
        return apply_filters(qs, self.request, {"branch": "branch_id", "status": "state"}, Truck.State.values)

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["monitoring_details"] = getattr(self, "monitoring_details", {})
        return context

    @action(detail=True, methods=["get"])
    def thermal(self, request, pk=None):
        truck = self.get_object()
        route = Route.objects.select_related("driver").filter(pk=truck.current_route_id).first()
        now = timezone.now()
        latest = TemperatureReading.objects.filter(route=route, recorded_at__lte=now,
            assignment__ended_at__isnull=True, assignment__started_at__lte=now,
            assignment__sensor__status="ACTIVO").order_by("-recorded_at", "-received_at", "-id").first() if route else None
        gaps = monitoring_gaps(request.user, truck_id=truck.pk, now=now)
        state = current_route_state(route, now=now) if route else "SIN_DATOS"
        if gaps and state == "NORMAL":
            state = "SIN_DATOS"
        # Incluye sensores inactivos aún asignados, sin inventar mediciones.
        sensor_rows = []
        readings = TemperatureReading.objects.filter(route=route, recorded_at__lte=now).order_by("-recorded_at", "-id") if route else TemperatureReading.objects.none()
        assignments = SensorAssignment.objects.filter(truck=truck, ended_at__isnull=True, started_at__lte=now).select_related("sensor").order_by("sensor__code")
        for assignment in assignments:
            last = readings.filter(assignment=assignment).first()
            fresh = bool(last and last.recorded_at >= now-timedelta(seconds=MAX_GAP_SECONDS))
            connected = assignment.sensor.status == "ACTIVO" and fresh
            sensor_rows.append({"id": assignment.pk, "code": assignment.sensor.code,
                "status": assignment.sensor.status, "monitoring_ok": connected,
                "temperature_c": last.temperature_c if last else None,
                "recorded_at": last.recorded_at if last else None,
                "source": last.source if last else None})
        permitted_routes = visible_routes(request.user, Route.objects.filter(truck=truck))
        can_view_history = any(allowed(request.user, code) for code in ("view_all_routes", "view_own_routes"))
        vehicle = {
            "id": truck.pk, "code": truck.code, "plate": truck.plate,
            "state": truck.state, "state_label": truck.get_state_display(),
            "is_active": truck.is_active, "city": truck.city,
            "branch": truck.branch.name if truck.branch else None,
            "latitude": truck.latitude, "longitude": truck.longitude,
        }
        route_detail = {
            "id": route.pk, "code": route.code, "name": route.name, "date": route.date,
            "driver": route.driver.get_username(),
            "driver_name": route.driver.get_full_name() or route.driver.get_username(),
            "started_at": route.started_at, "ended_at": route.ended_at,
        } if route else None
        return Response({"truck": truck.pk, "route": route.pk if route else None,
                         "vehicle": vehicle, "route_detail": route_detail,
                         "active_alerts": ThermalAlert.objects.filter(route__in=permitted_routes,
                             incident__active_slot=1, recovered_at__isnull=True).count(),
                         "open_incidents": Incident.objects.filter(route__in=permitted_routes,
                             active_slot=1).count() if can_view_history else None,
                         "resolved_incidents": Incident.objects.filter(route__in=permitted_routes,
                             status=Incident.Status.RESOLVED).count() if can_view_history else None,
                         "sensors": sensor_rows, "checked_at": now,
                         "preventive_warning": any(row["monitoring_ok"] and preventive_warning(row["temperature_c"], row["recorded_at"], now) for row in sensor_rows) and state not in ("ALERTA_CRITICA", "CADENA_ROTA"),
                         "thermal_state": state, "monitoring_detail": gaps[0]["detail"] if gaps else None,
                         "temperature_c": latest.temperature_c if latest else None,
                         "recorded_at": latest.recorded_at if latest else None})

    @transaction.atomic
    def perform_update(self, serializer):
        truck = Truck.objects.select_for_update().get(pk=serializer.instance.pk)
        serializer.instance = truck
        if serializer.validated_data.get("is_active") is False:
            self.check_deactivation(truck)
        super().perform_update(serializer)

    def check_deactivation(self, truck):
        if truck.routes.filter(is_active=True).exists() or SensorAssignment.objects.filter(truck=truck, ended_at__isnull=True).exists():
            raise ValidationError("Cierre las rutas y asignaciones activas antes de desactivar el camión.")

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        truck = Truck.objects.select_for_update().get(pk=self.get_object().pk)
        self.check_deactivation(truck)
        truck.is_active = False
        truck.save(update_fields=["is_active"])
        return Response(status=status.HTTP_204_NO_CONTENT)
