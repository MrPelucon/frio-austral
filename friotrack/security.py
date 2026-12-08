"""Controles A01 (autorización), A02 (AES-GCM/TLS) y validación de entrada."""
import base64
import hashlib
import hmac
import json
import math
import os
import ssl
import re
import time
from urllib.parse import urlparse

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def _b64(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _unb64(value):
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


class Forbidden(PermissionError):
    pass


class CryptoBox:
    """AES-256-GCM; la clave de 32 bytes debe venir del sistema de secretos."""
    def __init__(self, key):
        if not isinstance(key, bytes) or len(key) != 32:
            raise ValueError("Se requiere una clave AES-256 de exactamente 32 bytes")
        self.aes = AESGCM(key)

    def encrypt(self, plaintext):
        nonce = os.urandom(12)
        ct = self.aes.encrypt(nonce, str(plaintext).encode(), None)
        return _b64(nonce + ct)

    def decrypt(self, ciphertext):
        raw = _unb64(ciphertext)
        return self.aes.decrypt(raw[:12], raw[12:], None).decode()


class TokenSigner:
    """Token HMAC de laboratorio, NO sustituto de OIDC/JWT productivo."""
    def __init__(self, secret):
        if not isinstance(secret, bytes) or len(secret) < 32:
            raise ValueError("La clave HMAC debe tener al menos 32 bytes")
        self.secret = secret

    def mint(self, subject, role, routes, duration_sec=3600):
        payload = {"sub": subject, "role": role, "routes": routes,
                   "exp": int(time.time()) + duration_sec}
        body = _b64(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode())
        sig = _b64(hmac.new(self.secret, body.encode(), hashlib.sha256).digest())
        return f"{body}.{sig}"

    def verify(self, token):
        try:
            body, signature = token.split(".")
            expected = _b64(hmac.new(self.secret, body.encode(), hashlib.sha256).digest())
            if not hmac.compare_digest(expected, signature):
                raise Forbidden("Firma no válida")
            payload = json.loads(_unb64(body))
            if int(payload["exp"]) <= int(time.time()):
                raise Forbidden("Token expirado")
            return payload
        except (ValueError, KeyError, TypeError, UnicodeDecodeError) as exc:
            raise Forbidden("Token malformado") from exc


def require_route(claims, route_id, driver_id):
    """A01: nunca confiar en un rol o ruta indicado por el cuerpo JSON."""
    if claims.get("role") != "conductor":
        raise Forbidden("Solo los conductores reportan telemetría")
    if claims.get("sub") != driver_id or route_id not in claims.get("routes", []):
        raise Forbidden("Conductor sin acceso a esta ruta")


def validate_temperature(value):
    if isinstance(value, bool) or not isinstance(value, (float, int)):
        raise ValueError("Temperatura debe ser numérica")
    # Comparar antes de convertir a float: los enteros arbitrariamente grandes
    # pueden desbordar math.isfinite al convertirlos.
    if not -100 <= value <= 80 or not math.isfinite(value):
        raise ValueError("Temperatura fuera de rango plausible")
    return float(value)


def strict_tls_context():
    context = ssl.create_default_context(purpose=ssl.Purpose.SERVER_AUTH)
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    context.check_hostname = True
    context.verify_mode = ssl.CERT_REQUIRED
    return context


def require_https(url):
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password:
        raise ValueError("El endpoint Cloud requiere HTTPS sin credenciales en URL")
    return url


def validate_credential_syntax(username, password):
    """Misma sintaxis que auth.User de Django; la autenticación sigue en Django."""
    if not isinstance(username, str) or not 1 <= len(username) <= 150:
        raise ValueError("Nombre de usuario inválido.")
    if not re.fullmatch(r"[\w.@+-]+", username):
        raise ValueError("Nombre de usuario contiene caracteres no permitidos.")
    if not isinstance(password, str) or not 1 <= len(password) <= 256 or "\x00" in password:
        raise ValueError("Contraseña de formato inválido.")
    return username, password
