"""Demo aislada sobre un servidor MySQL/MariaDB local ya iniciado."""
from getpass import getpass
import json
import os
from pathlib import Path
import re
import secrets

from scripts.database.configuration import parse_port
from scripts.database.connection import connect_application, connect_server, server_version
from scripts.database.detector import discover_endpoints, supported_version
from scripts.database.profiles import atomic_write
from scripts.database.provisioning import provision
from scripts.database.secret_storage import windows_protect

USERS = ("administrador", "gerencia", "hernan")
DEMO_PASSWORD = "DemoSegura123!"
IDENTITY_TABLE = "friotrack_demo_identity"


def demo_directory():
    return Path(os.environ.get("FRIOTRACK_DEMO_HOME") or
                Path(os.environ.get("LOCALAPPDATA") or Path.home()) /
                "FrioAustralTrack" / "demo-v2").resolve()


def new_profile(engine, port, ssl_ca=""):
    token = secrets.token_hex(10)
    return {
        "format": 2, "identity": secrets.token_hex(32),
        "config": {"DB_ENGINE": engine, "DB_HOST": "127.0.0.1",
                   "DB_PORT": str(parse_port(port)), "DB_NAME": "friodemo_" + token,
                   "DB_USER": "frio_demo_" + token,
                   "DB_PASSWORD": secrets.token_urlsafe(32) + "Aa1!", "DB_SSL_CA": ssl_ca},
        "django": secrets.token_urlsafe(64), "mfa": secrets.token_urlsafe(48),
        "users": dict.fromkeys(USERS, DEMO_PASSWORD),
    }


def validate_profile(profile):
    try:
        config = profile["config"]
        suffix = re.fullmatch(r"friodemo_([0-9a-f]{20})", config["DB_NAME"])
        if (profile["format"] != 2 or not suffix
                or config["DB_USER"] != "frio_demo_" + suffix.group(1)
                or config["DB_HOST"] != "127.0.0.1"
                or config["DB_ENGINE"] not in {"mysql", "mariadb"}
                or not re.fullmatch(r"[0-9a-f]{64}", profile["identity"])
                or set(profile["users"]) != set(USERS)):
            raise ValueError
        parse_port(config["DB_PORT"])
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        raise ValueError("Perfil de demo incompatible o inválido; no se modificará ninguna base.") from exc
    return profile


def read_profile(directory, protect=windows_protect):
    try:
        return validate_profile(json.loads(protect((directory / "perfil.dpapi").read_bytes(), decrypt=True)))
    except (OSError, UnicodeError, ValueError, ImportError) as exc:
        raise ValueError("No se pudo recuperar el perfil de demo. Conserve los archivos y use la cuenta Windows original.") from exc


def choose_endpoint(extra_ports=(), read=input, write=print):
    selected_ports = {parse_port(port) for port in extra_ports}
    candidates = [item for item in discover_endpoints(extra_ports)
                  if item.version and supported_version(item.version)
                  and (not selected_ports or item.port in selected_ports)]
    if not candidates:
        raise RuntimeError("No se encontró MySQL/MariaDB compatible activo. Inicie su servidor "
                           "y pruebe --demo --puerto PUERTO si usa uno distinto.")
    for index, item in enumerate(candidates, 1):
        write(f"  {index}. {item.engine} {item.version} en 127.0.0.1:{item.port}")
    if len(candidates) == 1:
        return candidates[0]
    answer = read("Seleccione el servidor de demostración: ").strip()
    if not answer.isdecimal() or not 1 <= int(answer) <= len(candidates):
        raise ValueError("Servidor no seleccionado.")
    return candidates[int(answer) - 1]


def ensure_unused(admin, config):
    """Nunca adoptar esquemas ni cuentas que existían antes de crear la demo."""
    with admin.cursor() as cursor:
        cursor.execute("SELECT COUNT(*) FROM information_schema.schemata WHERE schema_name IN (%s,%s)",
                       (config["DB_NAME"], "test_" + config["DB_NAME"]))
        if cursor.fetchone()[0]:
            raise ValueError("El esquema de demo o de pruebas ya existe; no se reutilizará.")
        cursor.execute("SELECT COUNT(*) FROM mysql.user WHERE User=%s", (config["DB_USER"],))
        if cursor.fetchone()[0]:
            raise ValueError("La cuenta SQL de demo ya existe; no se reutilizará.")


def create_identity(profile):
    conn = connect_application(profile["config"])
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=DATABASE()")
            if cursor.fetchone()[0]:
                raise ValueError("El esquema de demo no está vacío; no se inicializará.")
            cursor.execute("CREATE TABLE friotrack_demo_identity (id CHAR(64) PRIMARY KEY) ENGINE=InnoDB")
            cursor.execute("INSERT INTO friotrack_demo_identity (id) VALUES (%s)", (profile["identity"],))
        conn.commit()
    finally:
        conn.close()


def verify_identity(profile):
    """Autentica y confirma la identidad antes de cualquier migración o carga de datos."""
    import MySQLdb
    validate_profile(profile)
    conn = connect_application(profile["config"])
    try:
        engine, version = server_version(conn)
        if engine != profile["config"]["DB_ENGINE"] or not supported_version(version):
            raise ValueError("El motor de la demo cambió o no cumple la versión mínima.")
        with conn.cursor() as cursor:
            cursor.execute("SELECT id FROM friotrack_demo_identity LIMIT 2")
            if tuple(cursor.fetchall()) != ((profile["identity"],),):
                raise ValueError("La identidad de la base no coincide; no se ejecutarán migraciones.")
    except MySQLdb.Error as exc:
        if exc.args and exc.args[0] == 1146:
            raise ValueError("Falta la identidad de la demo; no se reutilizará una base desconocida o incompleta.") from exc
        raise
    finally:
        conn.close()
    return engine, version


def prepare_demo(directory, extra_ports=(), read=input, password_input=getpass):
    path = directory / "perfil.dpapi"
    key = directory / "certificados.pem"
    if path.exists():
        profile = read_profile(directory)
        if extra_ports and parse_port(profile["config"]["DB_PORT"]) not in extra_ports:
            raise ValueError("La demo ya tiene un puerto guardado. No se cambiará de servidor automáticamente.")
        if not key.is_file():
            raise ValueError("Falta la clave de firma de la demo. Recupere su respaldo.")
        verify_identity(profile)
        return profile
    if key.exists() or (directory / "mysql").exists() or (directory / "manifiesto-demo-v2").exists():
        raise ValueError("Hay datos o claves sin un perfil de demo válido. Use otra carpeta privada; no borre los datos.")
    endpoint = choose_endpoint(extra_ports, read)
    print("Se creará una base ficticia exclusiva y una cuenta SQL dedicada en el servidor seleccionado.")
    if read("¿Autoriza crear la demo en este servidor? [s/N]: ").strip().lower() not in {"s", "si", "sí"}:
        raise ValueError("Creación de demo cancelada.")
    ca = read("Ruta CA TLS (Enter si el servidor local no la exige): ").strip()
    if ca and not Path(ca).is_file():
        raise ValueError("El certificado CA indicado no existe.")
    ca = str(Path(ca).resolve()) if ca else ""
    admin_user = read("Usuario administrador SQL [root]: ").strip() or "root"
    admin_password = password_input("Contraseña administrativa SQL (no se guarda): ")
    admin = connect_server(host="127.0.0.1", port=endpoint.port, user=admin_user,
                           password=admin_password, ssl_ca=ca)
    del admin_password
    try:
        engine, version = server_version(admin)
        if not supported_version(version):
            raise ValueError("Servidor SQL no compatible con Django 5.2.")
        profile = new_profile(engine, endpoint.port, ca)
        ensure_unused(admin, profile["config"])
        # Guardar primero los secretos: ante DDL parcial no perder la identidad de la instalación.
        directory.mkdir(parents=True, exist_ok=True)
        atomic_write(path, windows_protect(json.dumps(profile).encode("utf-8")), replace=False)
        from friotrack.certificate_signing import generate_private_key_file
        fingerprint = generate_private_key_file(key)
        print("Huella pública de firma (SHA-256):", fingerprint)
        provision(admin, profile["config"], include_tests=True)
        create_identity(profile)
    finally:
        admin.close()
    verify_identity(profile)
    return profile


def configure_django(directory, profile):
    from dotenv import dotenv_values
    project = Path(__file__).resolve().parents[1]
    values = dotenv_values(project / "backend" / ".env.example", interpolate=False)
    os.environ.update({k: v or "" for k, v in values.items()})
    os.environ.update(profile["config"])
    os.environ.update(
        FRIOTRACK_DEMO_MODE="1", DJANGO_SETTINGS_MODULE="core.settings",
        DJANGO_SECRET_KEY=profile["django"], MFA_ENCRYPTION_KEY=profile["mfa"],
        MFA_REQUIRED_ROLES="", DJANGO_EMAIL_BACKEND="django.core.mail.backends.filebased.EmailBackend",
        FRIOTRACK_PANEL_URL="http://127.0.0.1:5173/", FRIOTRACK_RECOVERY_DOMAIN="127.0.0.1:8000",
        FRIOTRACK_MAILBOX=str(directory / "correo-demo"),
        FRIOTRACK_CERTIFICATE_SIGNING_KEY_FILE=str(directory / "certificados.pem"),
        VITE_API_BASE_URL="http://127.0.0.1:8000",
    )
