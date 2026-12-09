"""Autenticación web JWT. Refresh en cookie HttpOnly; CSRF en operaciones con cookie."""
import logging

from django.conf import settings
from django.contrib.auth import authenticate
from django.db import transaction
from django.middleware.csrf import get_token, rotate_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from django.views.csrf import csrf_failure as django_csrf_failure
from django.http import JsonResponse
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError, InvalidToken, AuthenticationFailed

from tracker.models import AuditEvent
from .authentication import SessionJWTAuthentication
from .mfa import decrypt_totp_secret, matching_totp_counter
from .models import MFADevice
from .serializers import LoginSerializer, user_profile
from .sessions import start_session, rotate_session, revoke_session, revoke_access_session

logger = logging.getLogger(__name__)
COOKIE = "friotrack_refresh"
COOKIE_PATH = "/api/"


def csrf_failure(request, reason=""):
    if request.path.startswith(("/api/auth/", "/api/v1/auth/")):
        return JsonResponse({"detail": "Validación CSRF fallida."}, status=403)
    return django_csrf_failure(request, reason=reason)


def private_response(data=None, code=200):
    response = Response(data, status=code)
    response["Cache-Control"] = "no-store"
    return response


def token_response(token, request, user=None):
    data = {"access": str(token.access_token), "csrfToken": get_token(request)}
    if user is not None:
        data["user"] = user_profile(user)
    response = private_response(data)
    response.set_cookie(COOKIE, str(token), max_age=max(0, int(token["exp"] - token.current_time.timestamp())),
        httponly=True, secure=not settings.DEBUG, samesite="Lax", path=COOKIE_PATH)
    return response


class CSRFView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return private_response({"csrfToken": get_token(request)})


@method_decorator(csrf_protect, name="dispatch")
class CookieAuthView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]


class LoginView(CookieAuthView):
    throttle_scope = "auth_login"

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        credentials = dict(serializer.validated_data)
        totp_code = credentials.pop("totp_code", "")
        user = authenticate(request=request, **credentials)
        if user is None or not user.is_active:
            return private_response({"detail": "Credenciales inválidas."}, 401)
        mfa_result = validate_login_mfa(user, totp_code)
        if mfa_result == "setup":
            return private_response({
                "detail": "Esta cuenta requiere MFA. Solicite enrolamiento al administrador.",
                "mfa_setup_required": True,
            }, 401)
        if mfa_result != "valid":
            return private_response({
                "detail": "Código MFA inválido o ausente.",
                "mfa_required": True,
            }, 401)
        old = request.COOKIES.get(COOKIE)
        if old:
            try:
                revoke_session(old)
            except (TokenError, InvalidToken, AuthenticationFailed):
                pass
        rotate_token(request)
        token = start_session(user)
        AuditEvent.objects.create(actor=user, action="JWT_LOGIN", detail="Sesión web iniciada")
        return token_response(token, request, user)


def validate_login_mfa(user, code):
    """Return valid/setup/invalid; consuming a TOTP counter prevents replay."""
    required = user.groups.filter(name__in=settings.MFA_REQUIRED_ROLES).exists()
    with transaction.atomic():
        device = MFADevice.objects.select_for_update().filter(
            user=user, enabled_at__isnull=False
        ).first()
        if device is None:
            return "setup" if required else "valid"
        try:
            secret = decrypt_totp_secret(device.encrypted_secret, settings.MFA_ENCRYPTION_KEY)
        except ValueError:
            logger.exception("No se pudo descifrar MFA para el usuario %s", user.pk)
            return "invalid"
        counter = matching_totp_counter(secret, code)
        if counter is None or counter <= device.last_counter:
            return "invalid"
        device.last_counter = counter
        device.save(update_fields=["last_counter"])
    return "valid"


class RefreshView(CookieAuthView):
    throttle_scope = "auth_refresh"

    def post(self, request):
        raw = request.COOKIES.get(COOKIE)
        if not raw:
            return private_response({"detail": "Sesión no disponible."}, 401)
        try:
            token = rotate_session(raw)
        except (TokenError, InvalidToken, AuthenticationFailed):
            return private_response({"detail": "Sesión inválida o expirada."}, 401)
        return token_response(token, request)


class LogoutView(CookieAuthView):
    throttle_scope = "auth_refresh"

    def post(self, request):
        raw = request.COOKIES.get(COOKIE)
        if raw:
            try:
                revoke_session(raw)
            except (TokenError, InvalidToken, AuthenticationFailed):
                pass
        # Access opcional: revoca la sesión aunque se haya perdido la cookie.
        try:
            authenticated = SessionJWTAuthentication().authenticate(request)
            if authenticated:
                user, token = authenticated
                revoke_access_session(user, token["sid"])
        except (InvalidToken, AuthenticationFailed):
            pass
        response = private_response(code=204)
        response.delete_cookie(COOKIE, path=COOKIE_PATH, samesite="Lax")
        return response


class MeView(APIView):
    def get(self, request):
        return private_response(user_profile(request.user))
