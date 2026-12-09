from rest_framework import serializers
from .models import Incident, CorrectiveAction


class ActionSerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source="actor.username", read_only=True)

    class Meta:
        model = CorrectiveAction
        fields = ("id", "incident", "actor", "actor_name", "kind", "description", "created_at")
        read_only_fields = fields


class ActionInput(serializers.Serializer):
    kind = serializers.ChoiceField(choices=CorrectiveAction.Kind.choices)
    description = serializers.CharField(max_length=3000, trim_whitespace=True)


class IncidentSerializer(serializers.ModelSerializer):
    route_code = serializers.CharField(source="route.code", read_only=True)
    truck = serializers.IntegerField(source="route.truck_id", read_only=True)

    class Meta:
        model = Incident
        fields = ("id", "route", "route_code", "truck", "status", "severity", "started_at",
                  "recovered_at", "resolved_at", "resolved_by", "created_at", "updated_at")
        read_only_fields = fields
