"""TOTP MFA utilities with encrypted secret storage and replay protection."""
import base64
import binascii
import hashlib
import hmac
import os
import struct
import time

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag


_AAD = b"frio-austral:mfa-secret:v1"


def new_totp_secret():
    return base64.b32encode(os.urandom(20)).decode("ascii").rstrip("=")


def _secret_bytes(secret):
    if not isinstance(secret, str):
        raise ValueError("Secreto TOTP inválido.")
    try:
        return base64.b32decode(secret.upper() + "=" * (-len(secret) % 8))
    except (ValueError, TypeError) as exc:
        raise ValueError("Secreto TOTP inválido.") from exc


def totp_code(secret, at=None, period=30, digits=6):
    counter = int((time.time() if at is None else at) // period)
    digest = hmac.new(_secret_bytes(secret), struct.pack(">Q", counter), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    value = struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF
    return str(value % (10 ** digits)).zfill(digits)


def matching_totp_counter(secret, code, at=None, window=1, period=30):
    if not isinstance(code, str) or len(code) != 6 or not code.isascii() or not code.isdigit():
        return None
    current = int((time.time() if at is None else at) // period)
    matched = []
    for counter in range(max(0, current - window), current + window + 1):
        expected = totp_code(secret, at=counter * period, period=period)
        if hmac.compare_digest(expected, code):
            matched.append(counter)
    return max(matched) if matched else None


def encrypt_totp_secret(secret, django_secret_key):
    key = hashlib.sha256(
        b"frio-austral:mfa-encryption:v1:" + django_secret_key.encode("utf-8")
    ).digest()
    nonce = os.urandom(12)
    encrypted = AESGCM(key).encrypt(nonce, _secret_bytes(secret), _AAD)
    return base64.urlsafe_b64encode(nonce + encrypted).decode("ascii")


def decrypt_totp_secret(ciphertext, django_secret_key):
    try:
        raw = base64.urlsafe_b64decode(ciphertext.encode("ascii"))
        if len(raw) < 29:
            raise ValueError("Secreto TOTP cifrado inválido.")
        key = hashlib.sha256(
            b"frio-austral:mfa-encryption:v1:" + django_secret_key.encode("utf-8")
        ).digest()
        secret = AESGCM(key).decrypt(raw[:12], raw[12:], _AAD)
        return base64.b32encode(secret).decode("ascii").rstrip("=")
    except (InvalidTag, ValueError, TypeError, UnicodeError, binascii.Error) as exc:
        raise ValueError("No se pudo descifrar el secreto TOTP.") from exc
