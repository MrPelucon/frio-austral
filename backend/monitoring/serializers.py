from rest_framework import serializers
from django.db import transaction
from .services import assign_sensor
from django.utils import timezone
import datetime
from tracker.models import TemperatureReading, ThermalAlert
from .models import Sensor, SensorAssignment
from .catalog import with_current_assignment


class SensorSerializer(serializers.ModelSerializer):
    current_assignment_id = serializers.IntegerField(read_only=True, allow_null=True, default=None)
    initial_truck_id = serializers.IntegerField(write_only=True, required=False, allow_null=True, min_value=1)
    device_status = serializers.CharField(source="status", read_only=True)
    assigned_truck_id = serializers.IntegerField(read_only=True, allow_null=True, default=None)
    assigned_truck_code = serializers.CharField(read_only=True, allow_null=True, default=None)
    available_for_assignment = serializers.SerializerMethodField()

    @transaction.atomic
    def create(self, validated_data):
        truck_id = validated_data.pop("initial_truck_id", None)
        sensor = super().create(validated_data)
        if truck_id is not None:
            assign_sensor(sensor_id=sensor.pk, truck_id=truck_id)
        return sensor

    def validate(self, data):
        if self.instance is not None and "initial_truck_id" in data:
            raise serializers.ValidationError({"initial_truck_id": "Use la operación de asignación."})
        return data

    def get_available_for_assignment(self, obj):
        return obj.status == Sensor.Status.ACTIVE and obj.assigned_truck_id is None

    def to_representation(self, instance):
        # Las respuestas POST/PATCH no provienen del queryset anotado.
        if not hasattr(instance, "effective_status"):
            instance = with_current_assignment(Sensor.objects.all()).get(pk=instance.pk)
        data = super().to_representation(instance)
        data["status"] = instance.effective_status
        return data

    class Meta:
        model = Sensor
        fields = ("id", "code", "status", "device_status", "description",
                  "assigned_truck_id", "assigned_truck_code", "current_assignment_id", "initial_truck_id", "available_for_assignment",
                  "created_at", "updated_at")
        read_only_fields = ("id", "created_at", "updated_at")


class AssignmentSerializer(serializers.ModelSerializer):
    sensor_code = serializers.CharField(source="sensor.code", read_only=True)
    truck_code = serializers.CharField(source="truck.code", read_only=True)

    class Meta:
        model = SensorAssignment
        fields = ("id", "sensor", "sensor_code", "truck", "truck_code", "started_at", "ended_at", "created_at", "updated_at")
        read_only_fields = fields


class AssignmentInput(serializers.Serializer):
    sensor_id = serializers.IntegerField(min_value=1)
    truck_id = serializers.IntegerField(min_value=1)
    started_at = serializers.DateTimeField(required=False)


class ChangeAssignmentInput(serializers.Serializer):
    truck_id = serializers.IntegerField(min_value=1, allow_null=True)
    expected_assignment_id = serializers.IntegerField(min_value=1, allow_null=True)


class CloseInput(serializers.Serializer):
    ended_at = serializers.DateTimeField(required=False)


class ReadingSerializer(serializers.ModelSerializer):
    sensor_code = serializers.CharField(source="assignment.sensor.code", read_only=True, default=None)
    sensor = serializers.IntegerField(source="assignment.sensor_id", read_only=True, default=None)
    truck_code = serializers.CharField(source="truck.code", read_only=True)
    thermal_state = serializers.SerializerMethodField()

    def get_thermal_state(self, obj):
        from friotrack.thermal_rules import normal
        return "NORMAL" if normal(obj.temperature_c) else "DESVIACION"

    class Meta:
        model = TemperatureReading
        fields = ("id", "route", "truck", "truck_code", "driver", "assignment", "sensor", "sensor_code", "source",
                  "recorded_at", "received_at", "temperature_c", "thermal_state")
        read_only_fields = fields


class AwareDateTimeField(serializers.DateTimeField):
    def to_internal_value(self, value):
        if isinstance(value, str):
            try:
                stamp = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                self.fail("invalid", format="ISO 8601")
            if timezone.is_naive(stamp):
                raise serializers.ValidationError("Incluya zona horaria en la fecha.")
        return super().to_internal_value(value)


class TemperatureField(serializers.FloatField):
    def to_internal_value(self, value):
        from friotrack.security import validate_temperature
        try:
            return validate_temperature(value)
        except ValueError as exc:
            raise serializers.ValidationError(str(exc)) from exc


class ReadingInput(serializers.Serializer):
    assignment_id = serializers.IntegerField(min_value=1)
    route_id = serializers.IntegerField(min_value=1)
    recorded_at = AwareDateTimeField()
    temperature_c = TemperatureField(min_value=-100, max_value=80)
    source = serializers.ChoiceField(choices=[TemperatureReading.Source.SIMULATED, TemperatureReading.Source.SENSOR],
                                    default=TemperatureReading.Source.SIMULATED)


class AlertSerializer(serializers.ModelSerializer):
    truck = serializers.IntegerField(source="route.truck_id", read_only=True)
    truck_code = serializers.CharField(source="route.truck.code", read_only=True)
    sensor_code = serializers.CharField(source="assignment.sensor.code", read_only=True, default=None)
    sensor = serializers.IntegerField(source="assignment.sensor_id", read_only=True, default=None)
    status = serializers.SerializerMethodField()

    def get_status(self, obj):
        if obj.recovered_at:
            return "RECUPERADA"
        return "ACTIVA" if obj.incident_id and obj.incident.active_slot == 1 else "LEGACY"

    class Meta:
        model = ThermalAlert
        fields = ("id", "route", "truck", "truck_code", "incident", "assignment", "sensor", "sensor_code", "kind", "started_at", "detected_at", "notified_at", "recovered_at", "status")
        read_only_fields = fields


class SimulationInput(serializers.Serializer):
    assignment_id = serializers.IntegerField(min_value=1)
    route_id = serializers.IntegerField(min_value=1)
    pattern = serializers.ChoiceField(choices=["normal", "desviacion", "critica", "perdida", "recuperacion"])
    samples = serializers.IntegerField(min_value=1, max_value=288, default=5)
    end_at = AwareDateTimeField(default=timezone.now)
