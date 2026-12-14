from django.contrib.auth import get_user_model
from django.db.models import Prefetch, Q
from django.utils import timezone
from rest_framework import generics, serializers
from accounts.permissions import allowed
from api.permissions import BusinessPermission
from monitoring.availability import active_monitoring_routes


class DriverSerializer(serializers.ModelSerializer):
    name = serializers.SerializerMethodField()
    assignments = serializers.SerializerMethodField()

    def get_name(self, driver):
        return driver.get_full_name() or driver.get_username()

    def get_assignments(self, driver):
        return [{"route": r.code, "truck": r.truck.code, "truck_id": r.truck_id} for r in driver.operational_routes]

    class Meta:
        model = get_user_model()
        fields = ("id", "username", "name", "email", "is_active", "assignments")


class Drivers(generics.ListAPIView):
    serializer_class = DriverSerializer
    permission_classes = [BusinessPermission]
    permission_map = {"GET": ("manage_fleet", "view_all_routes", "view_own_routes")}

    def get_queryset(self):
        user = self.request.user
        users = get_user_model().objects
        routes = active_monitoring_routes(timezone.now()).filter(truck__is_active=True).select_related("truck").order_by("-date", "code")
        eligible = users.with_perm("accounts.operate_own_routes", include_superusers=False)
        drivers = users.filter(Q(pk__in=eligible) | Q(routes__isnull=False)).distinct()
        if not (allowed(user, "manage_fleet") or allowed(user, "view_all_routes")):
            drivers = drivers.filter(pk=user.pk)
            routes = routes.filter(date=timezone.localdate())
        return drivers.prefetch_related(Prefetch("routes", queryset=routes, to_attr="operational_routes")).order_by("last_name", "first_name", "pk")
