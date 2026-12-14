"""Salida de inventario y comprobación opcional de la conexión configurada."""
import os
from pathlib import Path

from scripts.database.detector import (
    discover_installations, discover_endpoints, supported_version,
)
from scripts.database.configuration import parse_port


def configured_port(root):
    """Usa dotenv si está instalado, sin requerir dependencias para el inventario."""
    if os.environ.get("DB_PORT"):
        return parse_port(os.environ["DB_PORT"])
    path = Path(root) / "backend" / ".env"
    if path.is_file():
        try:
            from dotenv import dotenv_values
        except ImportError:
            return None
        value = dotenv_values(path, interpolate=False).get("DB_PORT")
        if value:
            return parse_port(value)
    return None


def check_configured_connection(root):
    """Prueba exclusivamente la cuenta y servidor local configurados; no cambia datos."""
    if not (Path(root) / "backend" / ".env").is_file():
        print("[ERROR] Falta backend/.env; configure una cuenta de aplicación.")
        return False
    try:
        import MySQLdb
        from scripts.local_setup import effective_backend_config
        from scripts.local_policy import validate_local
        from scripts.database.connection import connect_application, server_version
        config = effective_backend_config()
        validate_local(config)
        connection = connect_application(config)
        try:
            engine, version = server_version(connection)
        finally:
            connection.close()
        if not supported_version(version):
            print("[ERROR] La versión del servidor no cumple el mínimo de Django 5.2.")
            return False
        print(f"[OK] Conexión autenticada: {engine} {version}.")
        return True
    except ImportError:
        print("[ERROR] Faltan dependencias Python; instale backend/requirements.txt.")
    except ValueError as exc:
        print(f"[ERROR] {exc}")
    except MySQLdb.Error as exc:
        code = exc.args[0] if exc.args and isinstance(exc.args[0], int) else "desconocido"
        print(f"[ERROR] Conexión rechazada (código {code}). Revise host, puerto, usuario y permisos.")
    return False


def report(root, extra_ports=(), authenticate=False):
    print("FRÍO AUSTRAL TRACK | Detección local MySQL/MariaDB")
    print("\nInstalaciones detectadas:")
    installations = discover_installations()
    for item in installations:
        print(f"  [{item.kind}] {item.path} ({item.source})")
    if not installations:
        print("  No se localizaron ejecutables; un servidor TCP puede existir igualmente.")
    ports = list(extra_ports)
    try:
        configured = configured_port(root)
        if configured:
            ports.append(configured)
    except ValueError:
        print("  [AVISO] DB_PORT configurado no es válido; se omite.")
    print("\nPuertos locales (127.0.0.1):")
    for endpoint in discover_endpoints(ports):
        line = f"  {endpoint.port}: {endpoint.status}"
        if endpoint.version:
            meets_minimum = supported_version(endpoint.version)
            minimum = "cumple mínimo Django 5.2" if meets_minimum else "versión inferior al mínimo Django 5.2"
            line += f" | {endpoint.engine} {endpoint.version} | {minimum}"
        print(line)
    print("\nEl saludo no verifica credenciales. No se inició ni modificó ningún servidor.")
    if authenticate:
        return 0 if check_configured_connection(root) else 1
    return 0
