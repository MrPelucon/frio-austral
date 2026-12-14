"""Diagnóstico local de solo lectura. El informe contiene mensajes predefinidos."""
from dataclasses import dataclass
from datetime import datetime, timezone
import importlib
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

from scripts.database.errors import format_sql_error, sql_code
from scripts.database.detector import discover_installations, probe_port, supported_version
from scripts.database.configuration import mysql_configuration

LOG_PATTERNS = (
    (r"address already in use|bind on tcp/ip port|10048", "Puerto de la demo posiblemente ocupado. Cierre la instancia anterior y revise --detectar."),
    (r"access denied|authentication failed", "El registro contiene un rechazo de autenticación. Revise el perfil de la demo; no borre sus datos."),
    (r"permission denied|access is denied|operating system error number 5", "Posible falta de permisos de Windows sobre la carpeta privada."),
    (r"data dictionary initialization failed|unable to lock|innodb.*corrupt", "Posible problema de archivos InnoDB o del directorio de datos. Conserve una copia y revise el registro original."),
    (r"unknown variable|unknown option", "Opciones de arranque no reconocidas. Compruebe que la demo usa MySQL 8.4."),
)


@dataclass(frozen=True)
class Check:
    level: str
    message: str


def summarize_log(path):
    """Lee únicamente el final; nunca devuelve ni imprime líneas originales."""
    if not path.is_file():
        return []
    with path.open("rb") as source:
        source.seek(0, os.SEEK_END)
        source.seek(max(0, source.tell() - 65536))
        text = source.read(65536).decode("utf-8", errors="replace")
    return [message for pattern, message in LOG_PATTERNS if re.search(pattern, text, re.I)]


def diagnostic_home():
    return Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "FrioAustralTrack" / "diagnostico"


def save_report(checks):
    """Sobrescribe atómicamente el último diagnóstico, sin crecimiento ilimitado."""
    directory = diagnostic_home()
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "ultimo.log"
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory,
                                         prefix="diagnostico-", delete=False) as stream:
            temp = Path(stream.name)
            stream.write(datetime.now(timezone.utc).isoformat() + "\n")
            for check in checks:
                stream.write(f"[{check.level}] {check.message}\n")
        os.replace(temp, path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
    return path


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
    """Inspecciona la demo sin iniciar el servidor, descifrar secretos ni crear perfiles."""
    directory = Path(os.environ.get("FRIOTRACK_DEMO_HOME") or
                     Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "FrioAustralTrack" / "demo-v1")
    checks = []
    installations = discover_installations()
    if any(item.kind == "servidor" for item in installations):
        checks.append(Check("AVISO", "Ejecutable SQL localizado; la demo exige específicamente MySQL 8.4."))
    else:
        checks.append(Check("ERROR", "No se localizó un servidor SQL. Instale MySQL 8.4 para la demo o use --preparar con un servidor existente."))
    profile = (directory / "perfil.dpapi").is_file()
    data = (directory / "mysql").is_dir()
    ready = (directory / "mysql-listo").is_file()
    if data and not profile:
        checks.append(Check("ERROR", "Datos de demo sin perfil asociado. Recupere el perfil original; no borre datos."))
    elif ready and (not data or not profile):
        checks.append(Check("ERROR", "Marcador de demo inconsistente con los archivos privados. Revise la instalación."))
    elif not ready:
        checks.append(Check("AVISO", "Demo aún no marcada como lista; puede ser el primer inicio o un intento incompleto."))
    else:
        checks.append(Check("OK", "Archivos básicos de la demo presentes; su integridad no se ha comprobado."))
    try:
        hints = summarize_log(directory / "mysql.log")
    except OSError:
        checks.append(Check("AVISO", "No se pudo leer el registro MySQL de la demo."))
    else:
        for hint in hints:
            checks.append(Check("AVISO", "Registro histórico: " + hint))
        if not hints:
            checks.append(Check("AVISO", "No se encontraron patrones conocidos en el final del registro; esto no demuestra ausencia de errores."))
    checks.append(Check("AVISO", "No se inició MySQL ni se probó la autenticación de la demo."))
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
