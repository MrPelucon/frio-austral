"""Filtros validados y parametrizados por el ORM."""
from rest_framework import serializers
from rest_framework.exceptions import ValidationError


class HistoryFilters(serializers.Serializer):
    truck = serializers.IntegerField(min_value=1, required=False)
    sensor = serializers.IntegerField(min_value=1, required=False)
    branch = serializers.IntegerField(min_value=1, required=False)
    route = serializers.IntegerField(min_value=1, required=False)
    start = serializers.DateTimeField(required=False)
    end = serializers.DateTimeField(required=False)
    status = serializers.CharField(max_length=30, required=False)
    source = serializers.CharField(max_length=10, required=False)

    def validate(self, data):
        if "start" in data and "end" in data and data["start"] > data["end"]:
            raise serializers.ValidationError("start debe ser anterior o igual a end.")
        return data


def apply_filters(queryset, request, mapping, statuses=None):
    serializer = HistoryFilters(data=request.query_params)
    serializer.is_valid(raise_exception=True)
    for key, value in serializer.validated_data.items():
        if key not in mapping:
            raise ValidationError({key: "Filtro no disponible para este recurso."})
        if key == "status" and statuses is not None and value not in statuses:
            raise ValidationError({"status": "Estado inválido."})
        queryset = queryset.filter(**{mapping[key]: value})
    return queryset
