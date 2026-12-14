from rest_framework import serializers
from .models import Branch
from tracker.models import Truck


class BranchSerializer(serializers.ModelSerializer):
    class Meta:
        model = Branch
        fields = ("id", "code", "name", "city", "is_active", "created_at", "updated_at")
        read_only_fields = ("id", "created_at", "updated_at")


class TruckSerializer(serializers.ModelSerializer):
    branch_name = serializers.CharField(source="branch.name", read_only=True, default=None)
    current_route_id = serializers.IntegerField(read_only=True, default=None)
    assigned_driver_name = serializers.CharField(read_only=True, allow_null=True, default=None)
    assigned_driver_id = serializers.IntegerField(read_only=True, default=None)
    monitoring_detail = serializers.SerializerMethodField()

    def get_monitoring_detail(self, obj):
        return self.context.get("monitoring_details", {}).get(obj.pk)

    class Meta:
        model = Truck
        fields = ("id", "code", "plate", "state", "city", "branch", "branch_name",
                  "is_active", "latitude", "longitude", "created_at", "updated_at", "current_route_id", "assigned_driver_id", "assigned_driver_name", "monitoring_detail")
        read_only_fields = ("id", "created_at", "updated_at")

    def validate_latitude(self, value):
        if value is not None and not -90 <= value <= 90:
            raise serializers.ValidationError("Latitud inválida.")
        return value

    def validate_longitude(self, value):
        if value is not None and not -180 <= value <= 180:
            raise serializers.ValidationError("Longitud inválida.")
        return value

    def validate(self, data):
        branch = data.get("branch", self.instance.branch if self.instance else None)
        active = data.get("is_active", self.instance.is_active if self.instance else True)
        if active and (branch is None or not branch.is_active):
            raise serializers.ValidationError({"branch": "Seleccione una sede activa."})
        return data
