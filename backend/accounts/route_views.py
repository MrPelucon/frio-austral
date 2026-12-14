"""Rutas: consulta por propietario y gestión administrativa con historial protegido."""
from django.contrib.auth import get_user_model
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, serializers
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import BasePermission
from tracker.models import Route, Truck
from .permissions import allowed, can_view_route, visible_routes
from api.utils import domain_call


class RoutePermission(BasePermission):
    def has_permission(self, request, view):
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return any(allowed(request.user, p) for p in ("view_all_routes", "view_own_routes", "manage_fleet"))
        return allowed(request.user, "manage_fleet")

    def has_object_permission(self, request, view, obj):
        return allowed(request.user, "manage_fleet") or can_view_route(request.user, obj)


class RouteSerializer(serializers.ModelSerializer):
    truck_code = serializers.CharField(source="truck.code", read_only=True)

    driver_name = serializers.SerializerMethodField()

    def get_driver_name(self, obj):
        return obj.driver.get_full_name() or obj.driver.get_username()

    class Meta:
        model = Route
        fields = ("id", "code", "name", "truck", "truck_code", "driver", "driver_name", "date", "is_active", "started_at", "ended_at")
        read_only_fields = ("id", "truck_code")

    def validate(self, data):
        obj = self.instance
        def value(key, default=None):
            return data.get(key, getattr(obj, key, default))
        truck, driver = value("truck"), value("driver")
        start, end = value("started_at"), value("ended_at")
        active = value("is_active", True)
        if active and (not truck or not truck.is_active or not driver or not allowed(driver, "operate_own_routes")):
            raise ValidationError("Seleccione un vehículo y conductor habilitados.")
        if active and truck and Route.objects.filter(truck=truck, date=value("date", timezone.localdate()), is_active=True).exclude(pk=obj.pk if obj else None).exists():
            raise ValidationError("El vehículo ya tiene una ruta activa para ese día.")
        if end and (not start or end <= start or active):
            raise ValidationError("Una ruta terminada requiere inicio previo y estado inactivo.")
        if start and timezone.localdate(start) != value("date", timezone.localdate()):
            raise ValidationError({"started_at": "El inicio debe corresponder al día de la ruta."})
        if obj and (obj.readings.exists() or obj.incidents.exists() or obj.deliveries.exists()):
            for key in ("truck", "driver", "date", "code"):
                if key in data and data[key] != getattr(obj, key):
                    raise ValidationError({key: "No se puede cambiar la identidad de una ruta con historial."})
            if "started_at" in data and start != obj.started_at:
                if obj.started_at is not None or start is None or obj.readings.filter(recorded_at__lt=start).exists():
                    raise ValidationError({"started_at": "No se puede alterar ni excluir el historial."})
            if end and obj.readings.filter(recorded_at__gt=end).exists():
                raise ValidationError("El cierre no puede excluir mediciones históricas.")
        if obj and obj.ended_at and data:
            raise ValidationError("Una ruta finalizada no se modifica.")
        return data


class RouteListView(generics.ListCreateAPIView):
    serializer_class = RouteSerializer
    permission_classes = [RoutePermission]

    def get_queryset(self):
        qs = Route.objects.select_related("truck", "driver").order_by("pk")
        return qs if allowed(self.request.user, "manage_fleet") else visible_routes(self.request.user, qs)

    @transaction.atomic
    def perform_create(self, serializer):
        Truck.objects.select_for_update().get(pk=serializer.validated_data["truck"].pk)
        serializer.validate(serializer.validated_data)
        domain_call(serializer.save)


class RouteDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = RouteSerializer
    permission_classes = [RoutePermission]
    http_method_names = ["get", "patch", "put", "head", "options"]

    def get_object(self):
        route = get_object_or_404(Route.objects.select_related("truck"), pk=self.kwargs["pk"])
        self.check_object_permissions(self.request, route)
        return route

    @transaction.atomic
    def perform_update(self, serializer):
        serializer.instance = Route.objects.select_for_update().get(pk=serializer.instance.pk)
        truck = serializer.validated_data.get("truck", serializer.instance.truck)
        Truck.objects.select_for_update().get(pk=truck.pk)
        serializer.validate(serializer.validated_data)
        domain_call(serializer.save)
