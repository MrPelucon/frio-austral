from django.shortcuts import get_object_or_404
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from accounts.permissions import allowed, visible_routes, can_operate_route
from api.permissions import BusinessPermission
from api.filters import HistoryFilters
from api.utils import domain_call
from tracker.models import Route
from .models import Incident, CorrectiveAction
from .serializers import IncidentSerializer, ActionSerializer, ActionInput
from .services import attend_incident, add_action, resolve_incident

READ = ("view_all_routes", "view_own_routes")
MANAGE = ("manage_incidents",)


class IncidentViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = IncidentSerializer
    permission_classes = [BusinessPermission]
    permission_map = {"list": READ, "retrieve": READ, "attend": MANAGE, "resolve": MANAGE,
                      "actions": READ}

    def get_queryset(self):
        qs = Incident.objects.select_related("route", "route__truck").filter(
            route_id__in=visible_routes(self.request.user, Route.objects.all()).values("pk")
        ).order_by("-started_at", "-pk")
        mapping = {"route": "route_id", "truck": "route__truck_id", "sensor": "alerts__assignment__sensor_id",
                   "branch": "route__truck__branch_id", "start": "started_at__gte", "end": "started_at__lte",
                   "status": "status"}
        form = HistoryFilters(data=self.request.query_params)
        form.is_valid(raise_exception=True)
        for key, value in form.validated_data.items():
            if key not in mapping:
                raise ValidationError({key: "Filtro no disponible."})
            if key == "status":
                if value == "ABIERTA":
                    qs = qs.filter(active_slot=1)
                    continue
                if value not in Incident.Status.values:
                    raise ValidationError({"status": "Estado inválido."})
            qs = qs.filter(**{mapping[key]: value})
        return qs.distinct()

    @action(detail=True, methods=["post"])
    def attend(self, request, pk=None):
        obj = domain_call(attend_incident, incident_id=self.get_object().pk)
        return Response(self.get_serializer(obj).data)

    @action(detail=True, methods=["post"])
    def resolve(self, request, pk=None):
        obj = domain_call(resolve_incident, incident_id=self.get_object().pk, actor=request.user)
        return Response(self.get_serializer(obj).data)

    @action(detail=True, methods=["get", "post"])
    def actions(self, request, pk=None):
        incident = self.get_object()
        if request.method == "GET":
            paginator = PageNumberPagination()
            rows = paginator.paginate_queryset(incident.actions.select_related("actor").order_by("created_at", "pk"), request)
            return paginator.get_paginated_response(ActionSerializer(rows, many=True).data)
        if not allowed(request.user, "add_incident_action"):
            raise PermissionDenied("Sin permiso para registrar acciones.")
        if not (allowed(request.user, "view_all_routes") or can_operate_route(request.user, incident.route)):
            raise PermissionDenied("Ruta no autorizada para operar.")
        form = ActionInput(data=request.data)
        form.is_valid(raise_exception=True)
        obj = domain_call(add_action, incident_id=incident.pk, actor=request.user, **form.validated_data)
        return Response(ActionSerializer(obj).data, status=201)
