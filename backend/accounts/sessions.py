"""Emisión y rotación serializada de refresh JWT; no se almacena el JWT en la sesión."""
from datetime import datetime, timezone as utc
from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken
from rest_framework_simplejwt.tokens import RefreshToken
from .models import AccessSession


def _expiry(token):
    return datetime.fromtimestamp(token["exp"], tz=utc.utc)


@transaction.atomic
def start_session(user):
    if not user.is_active:
        raise InvalidToken("Credenciales inválidas.")
    token = RefreshToken.for_user(user)
    session = AccessSession.objects.create(user=user, refresh_jti=token["jti"], expires_at=_expiry(token))
    token["sid"] = str(session.pk)
    return token


def _locked_session(token, user):
    try:
        session = AccessSession.objects.select_for_update().get(
            pk=token.get("sid"), user=user, revoked_at__isnull=True, expires_at__gt=timezone.now(),
        )
    except (AccessSession.DoesNotExist, ValidationError, ValueError, TypeError, AttributeError) as exc:
        raise InvalidToken("Sesión inválida o revocada.") from exc
    if session.refresh_jti != token["jti"]:
        raise InvalidToken("Refresh revocado.")
    return session


@transaction.atomic
def rotate_session(raw):
    token = RefreshToken(raw)
    user = JWTAuthentication().get_user(token)
    session = _locked_session(token, user)
    token.blacklist()
    replacement = RefreshToken.for_user(user)
    replacement["sid"] = str(session.pk)
    # Límite absoluto de sesión: la rotación no amplía sus siete días.
    replacement["exp"] = int(session.expires_at.timestamp())
    session.refresh_jti = replacement["jti"]
    session.save(update_fields=["refresh_jti"])
    return replacement


@transaction.atomic
def revoke_session(raw):
    token = RefreshToken(raw)
    user = JWTAuthentication().get_user(token)
    session = _locked_session(token, user)
    token.blacklist()
    session.revoked_at = timezone.now()
    session.save(update_fields=["revoked_at"])


@transaction.atomic
def revoke_access_session(user, sid):
    # Permite cerrar sesión incluso si falta la cookie de refresh.
    session = AccessSession.objects.select_for_update().filter(pk=sid, user=user, revoked_at__isnull=True).first()
    if session:
        session.revoked_at = timezone.now()
        session.save(update_fields=["revoked_at"])
        from rest_framework_simplejwt.token_blacklist.models import OutstandingToken, BlacklistedToken
        outstanding = OutstandingToken.objects.filter(jti=session.refresh_jti, user=user).first()
        if outstanding:
            BlacklistedToken.objects.get_or_create(token=outstanding)
