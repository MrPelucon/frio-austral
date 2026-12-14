"""Configuración privada y persistente de la demo local de Windows."""
import ctypes
from ctypes import wintypes
from contextlib import contextmanager
import json
import msvcrt
import os
from pathlib import Path
import secrets
import socket


USERS = {"administrador": "Administrador", "gerencia": "Operaciones", "hernan": "Conductor"}


class Blob(ctypes.Structure):
    _fields_ = [("length", wintypes.DWORD), ("data", ctypes.c_void_p)]


def protect(data, *, decrypt=False):
    """DPAPI con alcance de usuario. Ninguna clave maestra se guarda en el proyecto."""
    buffer = ctypes.create_string_buffer(data)
    source = Blob(len(data), ctypes.cast(buffer, ctypes.c_void_p))
    target = Blob()
    api = ctypes.WinDLL("crypt32", use_last_error=True)
    function = api.CryptUnprotectData if decrypt else api.CryptProtectData
    if not function(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(target)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(target.data, target.length)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.c_void_p(target.data))


@contextmanager
def exclusive(directory):
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "inicio.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as exc:
            raise RuntimeError("Otra operación de Frío Austral está activa. Cierre su ventana antes de continuar.") from exc
        try:
            yield
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


def load_profile(directory):
    from friotrack.certificate_signing import generate_private_key_file
    path = directory / "perfil.dpapi"
    if path.is_file():
        profile = json.loads(protect(path.read_bytes(), decrypt=True))
    else:
        if (directory / "mysql").exists():
            raise RuntimeError("Hay datos previos sin su perfil asociado. Recupere el perfil de esta instalación.")
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        profile = dict(port=port, db=secrets.token_urlsafe(32), root=secrets.token_urlsafe(32),
                       django=secrets.token_urlsafe(64), mfa=secrets.token_urlsafe(48),
                       users={u: secrets.token_urlsafe(12) + "a2!" for u in USERS})
        pending = directory / "perfil.nuevo"
        pending.write_bytes(protect(json.dumps(profile).encode()))
        os.replace(pending, path)
    key = directory / "certificados.pem"
    if not key.exists():
        if (directory / "mysql").exists():
            raise RuntimeError("Falta la clave de firma de esta demo. Recupere su copia de seguridad.")
        fingerprint = generate_private_key_file(key)
        print("Huella pública de firma de esta demo (SHA-256):", fingerprint)
    return profile


def configure_django(directory, profile):
    from dotenv import dotenv_values
    project = Path(__file__).resolve().parents[1]
    values = dotenv_values(project / "backend" / ".env.example", interpolate=False)
    os.environ.update({k: v or "" for k, v in values.items()})
    os.environ.update(DJANGO_SETTINGS_MODULE="core.settings", DB_NAME="friotrackdemo", DB_USER="friotrackdemo",
                      DB_HOST="127.0.0.1", DB_PORT=str(profile["port"]), DB_PASSWORD=profile["db"],
                      DJANGO_SECRET_KEY=profile["django"], MFA_ENCRYPTION_KEY=profile["mfa"],
                      MFA_REQUIRED_ROLES="", DJANGO_EMAIL_BACKEND="django.core.mail.backends.filebased.EmailBackend",
                      FRIOTRACK_PANEL_URL="http://127.0.0.1:5173/", FRIOTRACK_MAILBOX=str(directory / "correo-demo"), FRIOTRACK_CERTIFICATE_SIGNING_KEY_FILE=str(directory / "certificados.pem"),
                      VITE_API_BASE_URL="http://127.0.0.1:8000")
