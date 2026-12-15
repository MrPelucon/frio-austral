"""Diagnóstico local de solo lectura. El informe contiene mensajes predefinidos."""
from dataclasses import dataclass
import importlib
import os
from pathlib import Path
import shutil
import sys

from scripts.database.diagnostic_log import save_report
from scripts.database.errors import format_sql_error, sql_code
from scripts.database.detector import probe_port, supported_version
from scripts.database.configuration import mysql_configuration

@dataclass(frozen=True)
class Check:
    level: str
    message: str


def dependency_checks():
    checks = [Check("OK" if sys.version_info >= (3, 10) else "ERROR",
                    "Python 3.10+ disponible." if sys.version_info >= (3, 10)
                    else "Instale Python 3.12.")]
    for module, name in (("MySQLdb", "mysqlclient"), ("django", "Django"), ("dotenv", "python-dotenv")):
        try:
            importlib.import_module(module)
        except (ImportError, OSError):
            checks.append(Check("ERROR", f"Falta {name} o no se puede cargar. Instale las dependencias Python del proyecto."))
        else:
            checks.append(Check("OK", f"{name} disponible."))
    checks.append(Check("OK", "Node.js y npm localizados.") if shutil.which("node") and
                  (shutil.which("npm.cmd") or shutil.which("npm")) else
                  Check("AVISO", "Node.js/npm no localizados; se requieren para iniciar la web."))
    return checks


def existing_checks(root):
    """Comprueba exclusivamente el destino local y no imprime parámetros privados."""
    if not (Path(root) / "backend" / ".env").is_file():
        return [Check("ERROR", "Falta backend/.env. Ejecute --preparar con el servidor encendido.")]
    try:
        import MySQLdb
        from scripts.local_setup import effective_backend_config
        from scripts.local_policy import validate_local
        from scripts.database.connection import connect_application, server_version
    except (ImportError, OSError):
        return [Check("ERROR", "Dependencias SQL no disponibles; ejecute --preparar.")]
    try:
        config = effective_backend_config()
        validate_local(config)
        data = mysql_configuration(config)
    except (ValueError, OSError):
        return [Check("ERROR", "Configuración local inválida o inaccesible. Revise backend/.env y las variables externas.")]
    checks = [Check("OK", "Configuración local válida.")]
    if data["DB_SSL_CA"] and not Path(data["DB_SSL_CA"]).is_file():
        return checks + [Check("ERROR", "El archivo indicado en DB_SSL_CA no existe o no es accesible.")]
    endpoint = probe_port(data["DB_PORT"])
    if endpoint.status == "sin respuesta TCP":
        checks.append(Check("AVISO", "El sondeo IPv4 no recibió respuesta; se comprobará la conexión real."))
    else:
        checks.append(Check("OK", "Puerto TCP local abierto."))
    try:
        conn = connect_application(data)
        try:
            engine, version = server_version(conn)
            if not supported_version(version):
                return checks + [Check("ERROR", "Servidor por debajo del mínimo de Django 5.2 o versión no reconocida.")]
            checks.append(Check("OK", "Conexión autenticada a un servidor " +
                                ("MariaDB" if engine == "mariadb" else "MySQL") + " de versión compatible mínima."))
            with conn.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
                cursor.execute("SELECT COUNT(*) FROM information_schema.tables "
                               "WHERE table_schema=DATABASE() AND table_name='django_migrations'")
                has_history = bool(cursor.fetchone()[0])
                if has_history:
                    cursor.execute("SELECT 1 FROM django_migrations LIMIT 1")
                    cursor.fetchone()
            if has_history:
                checks.append(Check("OK", "Historial Django accesible; no se verificaron todas las migraciones pendientes."))
            else:
                checks.append(Check("ERROR", "No se encontró historial de migraciones. Revise el destino y ejecute --migrar."))
            checks.append(Check("AVISO", "Solo se verificaron lecturas; no se comprobaron permisos de escritura o DDL."))
        finally:
            conn.close()
    except MySQLdb.Error as exc:
        checks.append(Check("ERROR", format_sql_error(sql_code(exc))))
    return checks


def demo_checks():
    """Diagnóstico del servidor externo, sin crear cuentas ni aplicar migraciones."""
    from scripts.database.demo_external import demo_directory, read_profile, verify_identity
    from scripts.database.detector import discover_endpoints
    directory = demo_directory()
    checks = []
    endpoints = discover_endpoints()
    if any(item.version and supported_version(item.version) for item in endpoints):
        checks.append(Check("OK", "Servidor MySQL/MariaDB compatible anunciado en un puerto habitual."))
    else:
        checks.append(Check("AVISO", "No hay servidor compatible anunciado en puertos habituales; compruebe el puerto personalizado."))
    if not (directory / "perfil.dpapi").is_file():
        return checks + [Check("AVISO", "Demo aún no configurada; inicie su servidor y ejecute --demo.")]
    if not (directory / "certificados.pem").is_file():
        checks.append(Check("ERROR", "Falta la clave de firma de la demo; recupere su respaldo."))
    try:
        import MySQLdb
    except ImportError:
        return checks + [Check("ERROR", "Faltan dependencias SQL; ejecute --demo.")]
    try:
        profile = read_profile(directory)
        verify_identity(profile)
        checks.append(Check("OK", "Perfil y base exclusiva de demo autenticados; identidad verificada."))
    except (ValueError, OSError):
        checks.append(Check("ERROR", "Perfil de demo o identidad no verificable. Conserve los datos; revise el servidor y la cuenta Windows."))
    except MySQLdb.Error as exc:
        checks.append(Check("ERROR", format_sql_error(sql_code(exc))))
    checks.append(Check("AVISO", "No se aplicaron migraciones ni se cambiaron contraseñas o datos."))
    return checks


def report(root, mode):
    checks = dependency_checks()
    checks += existing_checks(root) if mode == "existente" else demo_checks()
    print("FRÍO AUSTRAL TRACK | Diagnóstico " + mode)
    for check in checks:
        print(f"[{check.level}] {check.message}")
    try:
        path = save_report(checks)
        print("Informe de diagnóstico:", path)
    except OSError:
        print("[AVISO] No se pudo guardar el informe local.")
    return int(any(check.level == "ERROR" for check in checks))
