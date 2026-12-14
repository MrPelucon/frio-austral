"""Alta TOTP desde una sesión autenticada con confirmación de contraseña."""
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from .mfa import new_totp_secret, encrypt_totp_secret, decrypt_totp_secret, matching_totp_counter
from .models import MFADevice, AccessSession
from .views import private_response


class Enrollment(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "mfa_enroll"

    def get(self, request):
        enabled = MFADevice.objects.filter(user=request.user, enabled_at__isnull=False).exists()
        return private_response({"enabled": enabled})

    @transaction.atomic
    def post(self, request):
        user = get_user_model().objects.select_for_update().get(pk=request.user.pk)
        password = request.data.get("password")
        if not isinstance(password, str) or not user.check_password(password):
            return private_response({"detail": "Comprueba tu contraseña actual."}, 400)
        device = MFADevice.objects.select_for_update().filter(user=user).first()
        if device and device.enabled:
            return private_response({"detail": "MFA ya está activo."}, 409)
        if request.data.get("step") == "start":
            secret = new_totp_secret()
            MFADevice.objects.update_or_create(user=user, defaults={"encrypted_secret": encrypt_totp_secret(secret, settings.MFA_ENCRYPTION_KEY)})
            return private_response({"secret": secret})
        if request.data.get("step") != "confirm" or not device:
            return private_response({"detail": "Inicia la configuración de MFA."}, 400)
        secret = decrypt_totp_secret(device.encrypted_secret, settings.MFA_ENCRYPTION_KEY)
        counter = matching_totp_counter(secret, request.data.get("code"))
        if counter is None:
            return private_response({"detail": "El código no coincide. Revisa la hora del dispositivo."}, 400)
        device.enabled_at = timezone.now()
        device.last_counter = counter
        device.save(update_fields=["enabled_at", "last_counter"])
        # Un nuevo hash de la misma clave caduca también las sesiones del portal Django.
        user.set_password(password)
        user.save(update_fields=["password"])
        AccessSession.objects.filter(user=user, revoked_at__isnull=True).update(revoked_at=device.enabled_at)
        return private_response({"enabled": True})
