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


def validate_local(config):
    if (config.get("DB_ENGINE") or "mysql").lower() != "mysql":
        raise ValueError("El lanzador usa MySQL para la entrega. Configure DB_ENGINE=mysql manualmente.")
    if (config.get("DB_HOST") or "127.0.0.1") not in {"localhost", "127.0.0.1"}:
        raise ValueError("El lanzador solo admite MySQL local; use el procedimiento manual para servidores remotos.")
    if (config.get("DJANGO_DEBUG") or "").lower() not in {"1", "true"}:
        raise ValueError("Este instalador es solo para desarrollo local: DJANGO_DEBUG=1.")
    if len(config.get("DJANGO_SECRET_KEY") or "") < 50:
        raise ValueError("Complete DJANGO_SECRET_KEY con al menos 50 caracteres en backend/.env.")
    if not all(config.get(key) for key in ("DB_NAME", "DB_USER", "DB_PASSWORD")):
        raise ValueError("Complete DB_NAME, DB_USER y DB_PASSWORD en backend/.env.")
    if config["DB_USER"].lower() == "root":
        raise ValueError("Use un usuario MySQL dedicado, no root.")
    origins = (config.get("CORS_ALLOWED_ORIGINS") or "").split(",")
    if "http://127.0.0.1:5173" not in {value.strip() for value in origins}:
        raise ValueError("Agregue http://127.0.0.1:5173 a CORS_ALLOWED_ORIGINS.")
    hosts = (config.get("DJANGO_ALLOWED_HOSTS") or "localhost,127.0.0.1").split(",")
    if "127.0.0.1" not in {value.strip() for value in hosts} or "*" in hosts:
        raise ValueError("Agregue 127.0.0.1 a DJANGO_ALLOWED_HOSTS sin comodines.")


def validate_frontend(config):
    if config.get("VITE_API_BASE_URL") != "http://127.0.0.1:8000":
        raise ValueError("Configure VITE_API_BASE_URL=http://127.0.0.1:8000 para el inicio local.")
