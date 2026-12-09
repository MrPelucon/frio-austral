"""JWT con verificación de sesión y usuario en cada solicitud."""
from django.utils import timezone
from django.core.exceptions import ValidationError
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken
from .models import AccessSession


class SessionJWTAuthentication(JWTAuthentication):
    def get_user(self, validated_token):
        user = super().get_user(validated_token)
        try:
            active = AccessSession.objects.filter(
                pk=validated_token.get("sid"), user=user, revoked_at__isnull=True,
                expires_at__gt=timezone.now(),
            ).exists()
        except (ValidationError, ValueError, TypeError, AttributeError):
            active = False
        if not active:
            raise InvalidToken("Sesión inválida o revocada.")
        return user
