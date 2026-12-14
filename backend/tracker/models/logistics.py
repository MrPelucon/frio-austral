from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q, F
from django.utils import timezone
from common.models import AuditedModel
from .fleet import Truck


class Route(AuditedModel):
    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=120)
    truck = models.ForeignKey(Truck, on_delete=models.PROTECT, related_name="routes")
    driver = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="routes")
    date = models.DateField(default=timezone.localdate)
    is_active = models.BooleanField(default=True)
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(ended_at__isnull=True) | Q(started_at__isnull=False, ended_at__gt=F("started_at")), name="ck_route_interval"),
        ]

    def clean(self):
        super().clean()
        if self.started_at and timezone.is_naive(self.started_at):
            raise ValidationError({"started_at": "La fecha debe incluir zona horaria."})
        if self.ended_at and (timezone.is_naive(self.ended_at) or not self.started_at or self.ended_at <= self.started_at):
            raise ValidationError({"ended_at": "El término debe ser posterior a un inicio válido."})

    def __str__(self):
        return f"{self.code}: {self.name}"


class Delivery(AuditedModel):
    class State(models.TextChoices):
        PENDIENTE = "PENDIENTE", "Pendiente"
        EN_RUTA = "EN_RUTA", "En ruta"
        ENTREGADO = "ENTREGADO", "Entregado conforme"
        RECHAZADO = "RECHAZADO", "Rechazado"
    route = models.ForeignKey(Route, related_name="deliveries", on_delete=models.PROTECT)
    client = models.CharField(max_length=130)
    address = models.CharField(max_length=220)
    description = models.CharField(max_length=240, blank=True)
    client_email = models.EmailField(blank=True)
    priority = models.PositiveSmallIntegerField(default=1)
    state = models.CharField(max_length=12, choices=State.choices, default=State.PENDIENTE)
    note = models.TextField(blank=True)
    evidence = models.FileField(upload_to="evidencias/", blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    def __str__(self): return f"{self.client} ({self.route.code})"


class OrderLine(models.Model):
    class Product(models.TextChoices):
        SAL = "SAL", "Salmón congelado"
        CEN = "CEN", "Centolla congelada"
        MER = "MER", "Merluza congelada"

    delivery = models.ForeignKey(Delivery, related_name="lines", on_delete=models.CASCADE)
    product = models.CharField(max_length=3, choices=Product.choices)
    kg = models.PositiveSmallIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["delivery", "product"], name="uq_order_product"),
            models.CheckConstraint(condition=Q(kg__gte=1, kg__lte=10000), name="ck_order_line_kg"),
        ]
