"""Politicas puras y comprobables del instalador."""
import re


def safe_identifier(value):
    # Se usa para identificadores SQL (no para valores de datos).
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,47}", value):
        raise ValueError("Use letras ASCII, digitos y guion bajo (maximo 48).")
    if value.lower() in {"mysql", "sys", "information_schema", "performance_schema", "root"}:
        raise ValueError("Nombre reservado; use una cuenta y una base dedicadas.")
    return value


def dotenv_quote(value):
    if any(ch in value for ch in ("\r", "\n", "\0")) or "${" in value:
        raise ValueError("Valor incompatible con .env; use otra contrasena.")
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


def render_env(template, updates):
    found = set()
    lines = []
    for line in template.splitlines():
        key = line.split("=", 1)[0]
        if key in updates:
            lines.append(key + "=" + dotenv_quote(updates[key]))
            found.add(key)
        else:
            lines.append(line)
    if set(updates) != found:
        raise ValueError("El ejemplo .env no contiene todos los parametros requeridos.")
    return "\n".join(lines) + "\n"


def grant_pattern(schema, partial_revokes):
    """Patron exacto para GRANT a nivel de base de datos MySQL."""
    safe_identifier(schema)
    return schema if partial_revokes else schema.replace("_", "\\_")


def write_new(path, contents):
    """No sobreescribir archivos existentes."""
    with path.open("x", encoding="utf-8") as out:
        out.write(contents)


def mysql_port(value):
    value = str(value or "3306")
    if not value.isascii() or not value.isdecimal() or not 1 <= int(value) <= 65535:
        raise ValueError("DB_PORT debe ser un entero entre 1 y 65535.")
    return int(value)


def mysql_error_action(code):
    """No intentar aprovisionar si el servidor no responde o hay un error ajeno a permisos."""
    if code in (1044, 1045, 1049):
        return "provision"
    return "stop"


def mysql_error_message(code):
    return {
        1044: "El usuario no tiene permisos para la base. Revise los GRANT del esquema.",
        1045: "Usuario o clave de MySQL incorrectos, o cuenta no permitida desde este host. Si la cuenta ya existe, use su clave real en backend/.env.",
        1049: "La base de datos no existe. Puede crearla con el aprovisionamiento local.",
        1410: "GRANT rechazado. Compruebe que exista la cuenta exacta usuario@localhost y que la cuenta administrativa tenga los privilegios necesarios con GRANT OPTION. En Workbench: SELECT CURRENT_USER(); SHOW GRANTS;",
        2002: "MySQL Server no responde. Inicie el servicio y compruebe host y puerto.",
        2003: "MySQL Server no responde. Inicie el servicio y compruebe host y puerto.",
        2005: "No se pudo resolver el host MySQL. Revise DB_HOST.",
        2026: "Error TLS de MySQL. Revise DB_SSL_CA y el certificado; no desactive TLS para evitar el error.",
        2059: "Error de plugin de autenticacion MySQL. Revise el servidor y el controlador.",
    }.get(code, "Revise el servicio MySQL y su configuracion en Workbench.")


def validate_local(config):
    mysql_port(config.get("DB_PORT"))
    if (config.get("DB_ENGINE") or "mysql").lower() != "mysql":
        raise ValueError("SETUP usa MySQL para la entrega. Configure DB_ENGINE=mysql manualmente.")
    if (config.get("DB_HOST") or "127.0.0.1") not in {"localhost", "127.0.0.1"}:
        raise ValueError("SETUP e INICIAR solo admiten MySQL local; use el procedimiento manual para servidores remotos.")
    if (config.get("DJANGO_DEBUG") or "").lower() not in {"1", "true"}:
        raise ValueError("Este instalador es solo para desarrollo local: DJANGO_DEBUG=1.")
    if len(config.get("DJANGO_SECRET_KEY") or "") < 50:
        raise ValueError("Complete DJANGO_SECRET_KEY con al menos 50 caracteres en backend/.env.")
    if not all(config.get(key) for key in ("DB_NAME", "DB_USER", "DB_PASSWORD")):
        raise ValueError("Complete DB_NAME, DB_USER y DB_PASSWORD en backend/.env.")
    safe_identifier(config["DB_USER"])
    safe_identifier(config["DB_NAME"])
    if len(config["DB_USER"]) > 32 or len(config["DB_NAME"]) > 43 or config["DB_NAME"].lower().startswith("test_"):
        raise ValueError("Use nombres dedicados: usuario de hasta 32 caracteres y base de hasta 43 sin prefijo test_.")
    origins = (config.get("CORS_ALLOWED_ORIGINS") or "").split(",")
    if "http://127.0.0.1:5173" not in {value.strip() for value in origins}:
        raise ValueError("Agregue http://127.0.0.1:5173 a CORS_ALLOWED_ORIGINS.")
    hosts = (config.get("DJANGO_ALLOWED_HOSTS") or "localhost,127.0.0.1").split(",")
    if "127.0.0.1" not in {value.strip() for value in hosts} or "*" in {value.strip() for value in hosts}:
        raise ValueError("Agregue 127.0.0.1 a DJANGO_ALLOWED_HOSTS sin comodines.")


def validate_frontend(config):
    if config.get("VITE_API_BASE_URL") != "http://127.0.0.1:8000":
        raise ValueError("Configure VITE_API_BASE_URL=http://127.0.0.1:8000 para el inicio local.")
