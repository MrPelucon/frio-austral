from django.core.exceptions import ValidationError
from django.db import models
from common.models import AuditedModel


class Truck(AuditedModel):
    class State(models.TextChoices):
        BODEGA = "BODEGA", "En bodega"
        RUTA = "RUTA", "En ruta"
        ENTREGADO = "ENTREGADO", "Entregado conforme"
        RECHAZADO = "RECHAZADO", "Rechazado"
    code = models.CharField(max_length=24, unique=True)
    plate = models.CharField(max_length=18, unique=True)
    state = models.CharField(max_length=12, choices=State.choices, default=State.BODEGA)
    city = models.CharField(max_length=80)
    branch = models.ForeignKey("fleet.Branch", on_delete=models.PROTECT, null=True, blank=True, related_name="trucks")
    is_active = models.BooleanField(default=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    def clean(self):
        super().clean()
        if self.latitude is not None and not -90 <= self.latitude <= 90:
            raise ValidationError({"latitude": "Latitud inválida."})
        if self.longitude is not None and not -180 <= self.longitude <= 180:
            raise ValidationError({"longitude": "Longitud inválida."})

    def __str__(self):
        return f"{self.code} · {self.plate}"
