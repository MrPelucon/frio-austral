"""Protección DPAPI de la contraseña SQL local, sin almacenar una clave maestra."""
import base64
import binascii

PREFIX = "dpapi:v1:"


def windows_protect(data, *, decrypt=False):
    from scripts.demo_profile import protect
    return protect(data, decrypt=decrypt)


def seal_password(password, protect=windows_protect):
    if not password or password.startswith(PREFIX):
        raise ValueError("Contraseña SQL vacía o con prefijo reservado.")
    try:
        return PREFIX + base64.urlsafe_b64encode(protect(password.encode("utf-8"))).decode("ascii")
    except (OSError, ImportError, AttributeError) as exc:
        raise ValueError("No se pudo proteger la contraseña SQL con DPAPI de Windows.") from exc


def resolve_password(value, protect=windows_protect):
    if not value.startswith(PREFIX):
        return value
    try:
        raw = base64.b64decode(value[len(PREFIX):], altchars=b"-_", validate=True)
        password = protect(raw, decrypt=True).decode("utf-8")
        if not password or password.startswith(PREFIX):
            raise ValueError("invalid")
        return password
    except (OSError, ImportError, AttributeError, UnicodeError, ValueError, binascii.Error) as exc:
        raise ValueError("No se pudo recuperar la contraseña SQL protegida; use la cuenta de Windows original o reconfigure la conexión.") from exc
