"""Entidades de la app. Datos de operación separados de la cola SQLite offline."""
import uuid
from django.conf import settings
from django.db import models
from django.utils import timezone


class Truck(models.Model):
    class State(models.TextChoices):
        BODEGA = "BODEGA", "En bodega"
        RUTA = "RUTA", "En ruta"
        ENTREGADO = "ENTREGADO", "Entregado conforme"
        RECHAZADO = "RECHAZADO", "Rechazado"
    code = models.CharField(max_length=24, unique=True)
    plate = models.CharField(max_length=18, unique=True)
    state = models.CharField(max_length=12, choices=State.choices, default=State.BODEGA)
    city = models.CharField(max_length=80)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    def __str__(self): return f"{self.code} · {self.plate}"


class Route(models.Model):
    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=120)
    truck = models.ForeignKey(Truck, on_delete=models.PROTECT, related_name="routes")
    driver = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="routes")
    date = models.DateField(default=timezone.localdate)
    is_active = models.BooleanField(default=True)
    def __str__(self): return f"{self.code}: {self.name}"


class Delivery(models.Model):
    class State(models.TextChoices):
        PENDIENTE = "PENDIENTE", "Pendiente"
        EN_RUTA = "EN_RUTA", "En ruta"
        ENTREGADO = "ENTREGADO", "Entregado conforme"
        RECHAZADO = "RECHAZADO", "Rechazado"
    route = models.ForeignKey(Route, related_name="deliveries", on_delete=models.CASCADE)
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


class TemperatureReading(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    route = models.ForeignKey(Route, related_name="readings", on_delete=models.PROTECT)
    truck = models.ForeignKey(Truck, related_name="readings", on_delete=models.PROTECT)
    driver = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    recorded_at = models.DateTimeField()
    received_at = models.DateTimeField(auto_now_add=True)
    temperature_c = models.FloatField()
    gps_encrypted = models.TextField(blank=True, default="")
    class Meta:
        indexes = [models.Index(fields=["route", "recorded_at"], name="tracker_temp_route_9d7a6a_idx")]
        ordering = ["recorded_at"]


class ThermalAlert(models.Model):
    class Kind(models.TextChoices):
        CRITICAL = "ALERTA_CRITICA", "Alerta crítica > -15 °C"
        BREAK = "RUPTURA_CADENA", "Riesgo ruptura > -12 °C"
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    route = models.ForeignKey(Route, on_delete=models.PROTECT, related_name="alerts")
    kind = models.CharField(max_length=20, choices=Kind.choices)
    started_at = models.DateTimeField()
    detected_at = models.DateTimeField()
    notified_at = models.DateTimeField(null=True, blank=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["route", "kind", "started_at"], name="uq_alert_interval")]
        ordering = ["-detected_at"]


class DeviceToken(models.Model):
    """Solo se almacena SHA-256 del token aleatorio; se entrega una sola vez."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    token_hash = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    active = models.BooleanField(default=True)


class AssistanceRequest(models.Model):
    route = models.ForeignKey(Route, on_delete=models.PROTECT)
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    note = models.CharField(max_length=300, blank=True)


class AuditEvent(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=90)
    detail = models.CharField(max_length=255, blank=True)
    recorded_at = models.DateTimeField(auto_now_add=True)
