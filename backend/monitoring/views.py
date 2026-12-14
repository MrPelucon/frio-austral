from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import viewsets, mixins, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied, ValidationError
from accounts.permissions import allowed, can_operate_route, visible_routes, can_view_route
from api.permissions import BusinessPermission
from api.filters import apply_filters, HistoryFilters
from api.utils import domain_call
from tracker.models import Route, TemperatureReading, ThermalAlert
from .models import Sensor, SensorAssignment
from .catalog import with_current_assignment
from .serializers import (SensorSerializer, AssignmentSerializer, AssignmentInput, CloseInput, ChangeAssignmentInput,
                          ReadingSerializer, ReadingInput, AlertSerializer, SimulationInput)
from .services import assign_sensor, close_assignment, register_reading, simulate_samples, change_sensor_assignment

READ = ("view_all_routes", "view_own_routes", "manage_monitoring")
MANAGE = ("manage_monitoring",)


def route_scope(request):
    return visible_routes(request.user, Route.objects.all())


def can_read_all(user):
    return allowed(user, "view_all_routes") or allowed(user, "manage_monitoring")


class SensorViewSet(viewsets.ModelViewSet):
    serializer_class = SensorSerializer
    permission_classes = [BusinessPermission]
    permission_map = {"list": READ, "retrieve": READ, "create": MANAGE, "update": MANAGE,
                      "partial_update": MANAGE, "destroy": MANAGE, "change_assignment": MANAGE}

    def get_queryset(self):
        now = timezone.now()
        qs = with_current_assignment(Sensor.objects.order_by("code"), now=now)
        if not can_read_all(self.request.user):
            # Una asignación histórica no concede acceso a la flota actual.
            trucks = route_scope(self.request).filter(is_active=True, date=timezone.localdate(now),
                truck__is_active=True, ended_at__isnull=True).values("truck_id")
            qs = qs.filter(assigned_truck_id__in=trucks)
        return apply_filters(qs, self.request, {"status": "effective_status"}, Sensor.Status.values)

    @action(detail=True, methods=["post"], url_path="change-assignment")
    def change_assignment(self, request, pk=None):
        sensor = self.get_object()
        form = ChangeAssignmentInput(data=request.data)
        form.is_valid(raise_exception=True)
        domain_call(change_sensor_assignment, sensor_id=sensor.pk, **form.validated_data)
        sensor = with_current_assignment(Sensor.objects.all()).get(pk=sensor.pk)
        return Response(self.get_serializer(sensor).data)

    @transaction.atomic
    def perform_update(self, serializer):
        serializer.instance = Sensor.objects.select_for_update().get(pk=serializer.instance.pk)
        domain_call(serializer.save)

    def perform_create(self, serializer):
        domain_call(serializer.save)

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        sensor = Sensor.objects.select_for_update().get(pk=self.get_object().pk)
        sensor.status = Sensor.Status.INACTIVE
        sensor.save(update_fields=["status"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class AssignmentViewSet(mixins.CreateModelMixin, viewsets.ReadOnlyModelViewSet):
    serializer_class = AssignmentSerializer
    permission_classes = [BusinessPermission]
    permission_map = {"list": READ, "retrieve": READ, "create": MANAGE, "close": MANAGE}

    def get_queryset(self):
        qs = SensorAssignment.objects.select_related("sensor", "truck").order_by("-started_at", "-pk")
        if not can_read_all(self.request.user):
            qs = qs.filter(truck_id__in=route_scope(self.request).filter(is_active=True, date=timezone.localdate()).values("truck_id"))
        return apply_filters(qs, self.request, {"truck": "truck_id", "sensor": "sensor_id", "branch": "truck__branch_id",
            "start": "started_at__gte", "end": "started_at__lte"})

    def create(self, request, *args, **kwargs):
        form = AssignmentInput(data=request.data)
        form.is_valid(raise_exception=True)
        obj = domain_call(assign_sensor, **form.validated_data)
        return Response(self.get_serializer(obj).data, status=201)

    @action(detail=True, methods=["post"])
    def close(self, request, pk=None):
        obj = self.get_object()
        form = CloseInput(data=request.data)
        form.is_valid(raise_exception=True)
        obj = domain_call(close_assignment, assignment_id=obj.pk, **form.validated_data)
        return Response(self.get_serializer(obj).data)


class ReadingViewSet(mixins.CreateModelMixin, viewsets.ReadOnlyModelViewSet):
    serializer_class = ReadingSerializer
    permission_classes = [BusinessPermission]
    permission_map = {"list": READ, "retrieve": READ, "create": ("register_readings",), "simulate": ("register_readings",)}

    def get_queryset(self):
        qs = TemperatureReading.objects.select_related("assignment__sensor", "truck", "route").order_by("-recorded_at", "-id")
        if not allowed(self.request.user, "view_all_routes"):
            qs = qs.filter(route_id__in=route_scope(self.request).values("pk"))
        from django.db.models import Q
        state = self.request.query_params.get("status")
        normal = Q(temperature_c__gte=-22, temperature_c__lte=-18)
        if state == "NORMAL":
            qs = qs.filter(normal)
        elif state == "DESVIACION":
            qs = qs.exclude(normal)
        elif state:
            raise ValidationError({"status": "Use NORMAL o DESVIACION."})
        source = self.request.query_params.get("source")
        if source and source not in TemperatureReading.Source.values:
            raise ValidationError({"source": "Origen inválido."})
        # status se validó arriba; la condición redundante sobre el origen no se aplica.
        from api.filters import HistoryFilters
        filters = HistoryFilters(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        mapping = {"route": "route_id", "truck": "truck_id", "sensor": "assignment__sensor_id",
            "branch": "truck__branch_id", "start": "recorded_at__gte", "end": "recorded_at__lte", "source": "source"}
        for key, value in filters.validated_data.items():
            if key != "status":
                qs = qs.filter(**{mapping[key]: value})
        return qs

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        form = ReadingInput(data=request.data)
        form.is_valid(raise_exception=True)
        route = get_object_or_404(Route.objects.select_related("truck"), pk=form.validated_data["route_id"])
        if not (allowed(request.user, "view_all_routes") or can_operate_route(request.user, route)):
            raise PermissionDenied("Ruta no autorizada.")
        if form.validated_data["source"] == TemperatureReading.Source.SENSOR:
            raise PermissionDenied("Origen SENSOR reservado al canal de dispositivo.")
        if not allowed(request.user, "view_all_routes"):
            if not route.started_at and timezone.localdate(form.validated_data["recorded_at"]) != route.date:
                raise PermissionDenied("Fecha fuera del día asignado.")
        obj = domain_call(register_reading, actor=request.user, **form.validated_data)
        return Response(self.get_serializer(obj).data, status=201)

    @action(detail=False, methods=["post"])
    def simulate(self, request):
        form = SimulationInput(data=request.data)
        form.is_valid(raise_exception=True)
        rows = domain_call(simulate_samples, actor=request.user, **form.validated_data)
        return Response({"count": len(rows), "readings": self.get_serializer(rows, many=True).data}, status=201)


class AlertViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AlertSerializer
    permission_classes = [BusinessPermission]
    permission_map = {"list": (*READ, "view_fleet"), "retrieve": READ}

    def get_queryset(self):
        qs = ThermalAlert.objects.select_related("incident", "route", "route__truck", "assignment").filter(route_id__in=route_scope(self.request).values("pk")).order_by("-detected_at", "-id")
        state = self.request.query_params.get("status")
        if state in ("ACTIVA", "RECUPERADA", "LEGACY"):
            from api.filters import HistoryFilters
            if state == "ACTIVA":
                qs = qs.filter(incident__active_slot=1, recovered_at__isnull=True)
            elif state == "RECUPERADA":
                qs = qs.filter(recovered_at__isnull=False)
            else:
                qs = qs.filter(incident__isnull=True)
            filters = HistoryFilters(data=self.request.query_params)
            filters.is_valid(raise_exception=True)
            mapping = {"route": "route_id", "truck": "route__truck_id", "branch": "route__truck__branch_id",
                       "sensor": "assignment__sensor_id", "start": "detected_at__gte", "end": "detected_at__lte"}
            for key, value in filters.validated_data.items():
                if key != "status":
                    if key not in mapping:
                        raise ValidationError({key: "Filtro no disponible."})
                    qs = qs.filter(**{mapping[key]: value})
            return qs
        return apply_filters(qs, self.request, {"route": "route_id", "truck": "route__truck_id", "branch": "route__truck__branch_id", "sensor": "assignment__sensor_id",
            "start": "detected_at__gte", "end": "detected_at__lte", "status": "kind"}, ThermalAlert.Kind.values)
