"""Credenciales publicas de demostracion, exclusivamente para desarrollo local."""
from pathlib import Path
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import CommandError
from tracker.models import Route
from accounts.roles import DEFAULT_ROLES

DEMO_PASSWORD = "DemoSegura123!"
DEMO_ACCOUNTS = {"gerencia": "gerente", "hernan": "conductor"}


def demo_users():
    """Reconoce las dos cuentas ordinarias de la flota ficticia, no usuarios reales."""
    User = get_user_model()
    users = list(User.objects.filter(username__in=DEMO_ACCOUNTS).order_by("username"))
    if len(users) != len(DEMO_ACCOUNTS):
        return []
    for user in users:
        if (not user.is_active or user.is_staff or user.is_superuser
                or user.user_permissions.exists()
                or set(user.groups.values_list("name", flat=True)) != {DEMO_ACCOUNTS[user.username]}
                or user.get_all_permissions() != {"accounts." + code for code in DEFAULT_ROLES[DEMO_ACCOUNTS[user.username]]}):
            return []
    # Comprobar la identidad de la demo original antes de ofrecer un cambio de clave.
    if not Route.objects.filter(code="RUTA-12", truck__code="CAM-12",
                                truck__plate="FA-0012", driver__username="hernan").exists():
        return []
    return users


def credentials_content():
    lines = [
        "FRIO-AUSTRAL TRACK - CREDENCIALES DEMO",
        "Exclusivamente para demostracion local. No usar en produccion.",
        "",
    ]
    for username, role in DEMO_ACCOUNTS.items():
        lines.extend([f"Usuario: {username}", f"Rol: {role}",
                      f"Password: {DEMO_PASSWORD}", ""])
    lines.extend(["Acceso: http://127.0.0.1:5173/",
                  "No contiene credenciales de administrador ni de MySQL."])
    return "\n".join(lines) + "\n"


def check_demo_file():
    path = Path(settings.REPO_DIR) / "credenciales demo.txt"
    content = credentials_content()
    try:
        # No seguir enlaces simbolicos ni sobrescribir un archivo ajeno.
        if path.is_symlink():
            raise OSError("Destino no permitido")
        if path.exists():
            if path.read_text(encoding="utf-8") != content:
                raise CommandError("credenciales demo.txt ya existe con otro contenido; revise o renombre ese archivo y reintente.")
    except (OSError, UnicodeError):
        raise CommandError("No se pudo escribir credenciales demo.txt. Revise permisos y vuelva a ejecutar bootstrap_local.") from None
    return path


def write_demo_credentials():
    if not settings.DEBUG:
        raise CommandError("Credenciales demo solo disponibles en desarrollo local.")
    users = demo_users()
    if not users or not all(user.check_password(DEMO_PASSWORD) for user in users):
        return False
    path = check_demo_file()
    if not path.exists():
        try:
            with path.open("x", encoding="utf-8") as out:
                out.write(credentials_content())
        except OSError:
            raise CommandError("No se pudo escribir credenciales demo.txt. Revise permisos y reintente.") from None
    return True
