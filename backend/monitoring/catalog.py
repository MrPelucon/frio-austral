"""Estado operativo del catálogo a partir de una asignación vigente."""
from django.db.models import Case, CharField, F, OuterRef, Subquery, Value, When
from django.utils import timezone
from .models import Sensor, SensorAssignment


def with_current_assignment(queryset, *, now=None):
    now = now or timezone.now()
    current = SensorAssignment.objects.filter(
        sensor_id=OuterRef("pk"), ended_at__isnull=True,
        started_at__lte=now, active_slot=1,
    ).order_by("-started_at", "-pk")
    return queryset.annotate(
        current_assignment_id=Subquery(current.values("pk")[:1]),
        assigned_truck_id=Subquery(current.values("truck_id")[:1]),
        assigned_truck_code=Subquery(current.values("truck__code")[:1]),
    ).annotate(
        effective_status=Case(
            When(assigned_truck_id__isnull=True, then=Value(Sensor.Status.INACTIVE)),
            default=F("status"), output_field=CharField(),
        ),
    )
