"""Una instancia MySQL 8.4 de loopback dedicada a los datos ficticios."""
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import subprocess
import time

import MySQLdb

from scripts.database.errors import format_sql_error, sql_code


def find_server():
    candidates = [shutil.which("mysqld.exe"),
                  Path(os.environ["ProgramFiles"]) / "MySQL/MySQL Server 8.4/bin/mysqld.exe"]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            result = subprocess.run([str(candidate), "--no-defaults", "--version"], capture_output=True,
                                    text=True, errors="replace")
            if result.returncode == 0 and " 8.4." in result.stdout:
                return Path(candidate).resolve()
    raise RuntimeError("La demo requiere MySQL Community Server 8.4 en PATH o su ruta habitual. "
                       "Use --detectar o --preparar si dispone de otro servidor compatible.")


def connect(profile, admin=False):
    return MySQLdb.connect(host="127.0.0.1", port=profile["port"], connect_timeout=2,
                           user="root" if admin else "friotrackdemo", passwd=profile["root" if admin else "db"],
                           **({} if admin else {"db": "friotrackdemo"}))


@contextmanager
def running_mysql(binary, directory, profile):
    from scripts.local_start import port_available
    if not port_available(profile["port"]):
        raise RuntimeError("El puerto reservado para la demo está ocupado. Cierre el servicio en conflicto; "
                           "ejecute --detectar --puerto " + str(profile["port"]) + ". No se modificaron datos.")
    data = directory / "mysql"
    log = directory / "mysql.log"
    base = [str(binary), "--no-defaults", "--basedir=" + str(binary.parent.parent),
            "--log-error=" + str(log), "--mysqlx=OFF", "--innodb-buffer-pool-size=64M"]
    if not data.is_dir():
        # Preparar en otro directorio impide confundir un intento incompleto con una base inicializada.
        import tempfile
        with tempfile.TemporaryDirectory(dir=directory, prefix="instalando-") as temporary:
            initial = Path(temporary) / "datos"
            try:
                subprocess.run([*base, "--datadir=" + str(initial), "--initialize"], check=True)
            except subprocess.CalledProcessError as exc:
                raise RuntimeError("No se pudo inicializar el directorio MySQL de la demo. "
                                   "Revise permisos y ejecute --diagnosticar demo.") from exc
            initial.rename(data)

    command = [*base, "--datadir=" + str(data), "--bind-address=127.0.0.1",
               "--port=" + str(profile["port"]), "--max-connections=60"]
    ready = directory / "mysql-listo"
    init = directory / "alta-local.sql"
    if not ready.exists():
        # Los valores se generan con token_urlsafe y nunca provienen de la interfaz.
        init.write_text(
            "ALTER USER 'root'@'localhost' IDENTIFIED BY '" + profile["root"] + "';\n"
            "CREATE DATABASE IF NOT EXISTS friotrackdemo CHARACTER SET utf8mb4;\n"
            "CREATE USER IF NOT EXISTS 'friotrackdemo'@'127.0.0.1' IDENTIFIED BY '" + profile["db"] + "';\n"
            "GRANT ALL ON friotrackdemo.* TO 'friotrackdemo'@'127.0.0.1';\n"
            "GRANT ALL ON `test\\_friotrackdemo`.* TO 'friotrackdemo'@'127.0.0.1';\n",
            encoding="ascii")
        command.append("--init-file=" + str(init))
    process = None
    verified = False
    last_code = None
    try:
        process = subprocess.Popen(command, creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
        deadline = time.monotonic() + 75
        while process.poll() is None and time.monotonic() < deadline:
            try:
                connection = connect(profile)
            except MySQLdb.Error as exc:
                last_code = sql_code(exc)
                time.sleep(.4)
            else:
                with connection, connection.cursor() as cursor:
                    cursor.execute("SELECT @@datadir")
                    if Path(cursor.fetchone()[0]).resolve() != data.resolve():
                        raise RuntimeError("El puerto de la demo está ocupado por otro servidor MySQL.")
                verified = True
                break
        if not verified:
            detail = format_sql_error(last_code) if last_code is not None else "El servidor no llegó a aceptar conexiones."
            state = "Terminó el proceso MySQL." if process.poll() is not None else "Se agotó la espera de inicio."
            raise RuntimeError(f"MySQL de demostración no inició. {state} {detail} "
                               "Ejecute --diagnosticar demo; no elimine los datos. Registro: " + str(log))
        ready.touch()
        init.unlink(missing_ok=True)
        yield
    finally:
        init.unlink(missing_ok=True)
        if process is not None and process.poll() is None:
            if verified:
                try:
                    with connect(profile, admin=True) as connection, connection.cursor() as cursor:
                        cursor.execute("SHUTDOWN")
                except MySQLdb.Error:
                    pass
            try:
                process.wait(timeout=15 if verified else 2)
            except subprocess.TimeoutExpired:
                process.terminate()
                process.wait()
