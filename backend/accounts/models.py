"""Sesiones JWT revocables y catálogo de permisos de negocio."""
import uuid

from django.conf import settings
from django.db import models


class AccessSession(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="jwt_sessions")
    refresh_jti = models.CharField(max_length=255, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        permissions = (("manage_access","Administrar usuarios y roles operacionales"),("view_fleet","Consultar panel general de flota"),("view_all_routes","Consultar todas las rutas"),("view_own_routes","Consultar rutas asignadas"),("operate_own_routes","Operar rutas propias del día"),("manage_fleet","Administrar flota y sedes"),("manage_monitoring","Administrar sensores y asignaciones"),("register_readings","Registrar mediciones autorizadas"),("manage_incidents","Atender y resolver incidencias"),("add_incident_action","Registrar acciones y observaciones"),("request_assistance","Solicitar asistencia operativa"))
        indexes = [models.Index(fields=["user", "expires_at"], name="ix_access_user_exp")]


class MFADevice(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="mfa_device")
    encrypted_secret = models.CharField(max_length=128)
    enabled_at = models.DateTimeField(null=True, blank=True)
    last_counter = models.BigIntegerField(default=-1)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def enabled(self):
        return self.enabled_at is not None
