"""Autenticación de dispositivo y validaciones de acceso (OWASP A01/A03)."""
import hashlib
import secrets
from django.core.exceptions import PermissionDenied
from django.utils import timezone
from .models import DeviceToken


def is_manager(user):
    return bool(user.is_authenticated and (user.is_superuser or user.groups.filter(name__in=["gerente", "operador_logistico"]).exists()))


def is_driver(user):
    return bool(user.is_authenticated and user.groups.filter(name="conductor").exists())


def require_manager(user):
    if not is_manager(user): raise PermissionDenied("Perfil gerencial requerido")


def require_driver(user):
    if not is_driver(user): raise PermissionDenied("Perfil conductor requerido")


def authenticate_device(request):
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer ") or len(header) > 200:
        return None
    token = header[7:]
    if not token or len(token) < 32 or any(c.isspace() for c in token):
        return None
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    record = DeviceToken.objects.select_related("user").filter(token_hash=digest, active=True, expires_at__gt=timezone.now()).first()
    if record and record.user.is_active and is_driver(record.user):
        return record.user
    return None


def mint_device_token(user, days=7):
    from datetime import timedelta
    raw = secrets.token_urlsafe(48)
    DeviceToken.objects.create(user=user, token_hash=hashlib.sha256(raw.encode()).hexdigest(), expires_at=timezone.now() + timedelta(days=days))
    return raw
