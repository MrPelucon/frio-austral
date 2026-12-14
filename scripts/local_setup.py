"""Configuracion local interactiva. No sobrescribe .env ni contrasenas."""
from getpass import getpass
from pathlib import Path
import os
import secrets
import sys
from scripts.database.configuration import mysql_configuration, parse_port
from scripts.database.connection import connect_application, connect_server, server_version
from scripts.local_policy import safe_identifier, render_env, write_new, grant_pattern, validate_local, validate_frontend

ROOT = Path(__file__).resolve().parents[1]
BACKEND_ENV = ROOT / "backend" / ".env"
FRONTEND_ENV = ROOT / "frontend" / ".env"


def yes(question):
    return input(question + " [s/N]: ").strip().lower() in {"s", "si", "sí"}


def read_config(path):
    from dotenv import dotenv_values
    return dotenv_values(path, interpolate=False)


def new_env(path):
    print("Configuracion inicial MySQL/MariaDB local. No se guardara la clave de root.")
    engine = (input("Motor [mysql/mariadb, por defecto mysql]: ").strip().lower() or "mysql")
    if engine not in {"mysql", "mariadb"}:
        raise ValueError("Seleccione mysql o mariadb.")
    database = safe_identifier(input("Base de datos [frio_austral]: ").strip() or "frio_austral")
    user = safe_identifier(input("Usuario de aplicacion [frio_app]: ").strip() or "frio_app")
    if len(database) > 43 or len(user) > 32:
        raise ValueError("Base: maximo 43 caracteres; usuario MySQL: maximo 32.")
    port = input("Puerto MySQL [3306]: ").strip() or "3306"
    port = str(parse_port(port))
    password = getpass("Clave MySQL de aplicacion (Enter para generar una aleatoria): ")
    if password:
        if len(password) < 12 or password.strip() != password or password != getpass("Repita la clave MySQL de aplicacion: "):
            raise ValueError("Use al menos 12 caracteres, sin espacios iniciales/finales, y confirme la clave.")
    else:
        password = secrets.token_urlsafe(32) + "Aa1!"
    updates = {"DJANGO_SECRET_KEY": secrets.token_urlsafe(64), "DB_ENGINE": engine,
               "DB_NAME": database, "DB_USER": user, "DB_PASSWORD": password,
               "DB_HOST": "127.0.0.1", "DB_PORT": port}
    from friotrack.certificate_signing import generate_private_key_file
    key_home = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "FrioAustralTrack" / "claves"
    key_path = (key_home / ("certificado-" + secrets.token_hex(12) + ".pem")).resolve()
    if key_path.is_relative_to(ROOT):
        raise ValueError("La clave de certificados requiere una ubicación fuera del proyecto.")
    updates["FRIOTRACK_CERTIFICATE_SIGNING_KEY_FILE"] = key_path.as_posix()
    updates["MFA_ENCRYPTION_KEY"] = secrets.token_urlsafe(48)
    contents = render_env(path.with_name(".env.example").read_text(encoding="utf-8"), updates)
    # Modo x: no sobrescribir, incluso si otro proceso crea el archivo.
    fingerprint = generate_private_key_file(key_path)
    try:
        write_new(path, contents)
    except Exception:
        key_path.unlink()
        raise
    print("Huella pública de certificados (SHA-256): " + fingerprint)
    print("Creado backend/.env. Conserve este archivo en privado.")


def connect(config, database=True):
    return connect_application(config, database=database)


def provision_local(config, tests_only=False):
    """Accion opt-in de administrador. No altera contrasenas de cuentas existentes."""
    config = mysql_configuration(config)
    if config["DB_HOST"] not in {"localhost", "127.0.0.1"}:
        raise ValueError("El aprovisionamiento automatico solo admite MySQL local.")
    db = safe_identifier(config["DB_NAME"])
    user = safe_identifier(config["DB_USER"])
    if len(db) > 43 or len(user) > 32:
        raise ValueError("Base: maximo 43 caracteres; usuario MySQL: maximo 32 para aprovisionamiento automatico.")
    print("Se aprovisionaran permisos para " + user + "@localhost sobre " + ("test_" if tests_only else "") + db + ".")
    # GRANT usa patrones en el nivel de base de datos; escapar underscores
    # cuando partial_revokes esta desactivado (modo MySQL habitual).
    admin_name = input("Usuario administrador MySQL [root]: ").strip() or "root"
    admin_password = getpass("Contrasena administrativa MySQL (no se guarda): ")
    connection = connect_server(host=config["DB_HOST"], port=config["DB_PORT"],
                                user=admin_name, password=admin_password,
                                ssl_ca=config["DB_SSL_CA"])
    del admin_password
    try:
        engine, _ = server_version(connection)
        if engine == "mariadb":
            raise ValueError("El aprovisionamiento automatico de MariaDB corresponde a la fase 3. "
                             "Prepare la base y el usuario con su administrador SQL y vuelva a ejecutar SETUP.")
        with connection.cursor() as cur:
            if not tests_only:
                cur.execute("CREATE DATABASE IF NOT EXISTS " + chr(96) + db + chr(96)
                            + " CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci")
                cur.execute("CREATE USER IF NOT EXISTS %s@'localhost' IDENTIFIED BY %s",
                            (user, config["DB_PASSWORD"]))
            # Verificar cuenta efectiva antes de conceder privilegios.
            app = connect(config, database=False)
            try:
                with app.cursor() as check:
                    check.execute("SELECT CURRENT_USER()")
                    if check.fetchone()[0] != user + "@localhost":
                        raise ValueError("La cuenta MySQL efectiva no coincide con usuario@localhost; use Workbench.")
            finally:
                app.close()
            cur.execute("SELECT @@GLOBAL.partial_revokes")
            partial_revokes = bool(cur.fetchone()[0])
            def grant(schema):
                pattern = grant_pattern(schema, partial_revokes)
                cur.execute("GRANT ALL PRIVILEGES ON " + chr(96) + pattern + chr(96)
                            + ".* TO %s@'localhost'", (user,))
            if not tests_only:
                grant(db)
            if tests_only or yes("Conceder tambien permisos sobre test_" + db + " para las pruebas Django"):
                grant("test_" + db)
        connection.commit()
    finally:
        connection.close()


def main():
    import MySQLdb
    if not BACKEND_ENV.exists():
        new_env(BACKEND_ENV)
    else:
        print("backend/.env existente: se conserva sin cambios.")
    config = effective_backend_config()
    validate_local(config)
    try:
        connect(config).close()
        print("Conexion MySQL de aplicacion correcta.")
    except MySQLdb.Error as exc:
        print("Conexion MySQL no disponible (codigo " + str(exc.args[0]) + ").")
        if not yes("Crear base y cuenta local si faltan y conceder permisos dedicados"):
            raise ValueError("Prepare la base y el usuario con MySQL Workbench; vuelva a ejecutar SETUP.")
        provision_local(config)
        connect(config).close()
        print("Conexion MySQL de aplicacion correcta.")
    else:
        if yes("Aprovisionar permisos de pruebas MySQL (requiere administrador local)"):
            provision_local(config, tests_only=True)
    if not FRONTEND_ENV.exists():
        write_new(FRONTEND_ENV, FRONTEND_ENV.with_name(".env.example").read_text(encoding="utf-8"))
    else:
        print("frontend/.env existente: se conserva sin cambios.")
    check_frontend()
    print("Configuracion local lista.")


def effective_backend_config():
    config = read_config(BACKEND_ENV)
    # Django da prioridad a las variables de entorno; no aprovisionar con
    # una configuracion distinta de la que usara al aplicar migraciones.
    for key in ("DB_ENGINE", "DB_NAME", "DB_USER", "DB_PASSWORD", "DB_HOST", "DB_PORT", "DB_SSL_CA",
                "DJANGO_DEBUG", "DJANGO_SECRET_KEY", "CORS_ALLOWED_ORIGINS", "DJANGO_ALLOWED_HOSTS"):
        if key in os.environ and os.environ[key] != config.get(key):
            raise ValueError("Variable externa " + key + " difiere de backend/.env; revise el entorno.")
    # Los valores de este instalador son literales, no interpolaciones dotenv.
    for key in ("DB_ENGINE", "DB_NAME", "DB_USER", "DB_PASSWORD", "DB_HOST", "DB_PORT", "DB_SSL_CA",
                "DJANGO_DEBUG", "DJANGO_SECRET_KEY", "CORS_ALLOWED_ORIGINS", "DJANGO_ALLOWED_HOSTS"):
        if "$"+"{" in (config.get(key) or ""):
            raise ValueError("Use valores literales en " + key + " para el instalador.")
    if os.environ.get("DJANGO_SETTINGS_MODULE", "core.settings") != "core.settings":
        raise ValueError("DJANGO_SETTINGS_MODULE debe ser core.settings para el inicio local.")
    if (config.get("DB_PASSWORD") or "").strip() != config.get("DB_PASSWORD"):
        raise ValueError("DB_PASSWORD no debe tener espacios iniciales o finales.")
    return config


def check_frontend():
    # Vite da prioridad a .env.local, .env.[mode], .env.[mode].local y entorno.
    for mode in ("development", "production"):
        config = {}
        for suffix in (".env", ".env.local", ".env." + mode, ".env." + mode + ".local"):
            path = FRONTEND_ENV.parent / suffix
            if path.exists():
                config.update(read_config(path))
        if "VITE_API_BASE_URL" in os.environ:
            config["VITE_API_BASE_URL"] = os.environ["VITE_API_BASE_URL"]
        validate_frontend(config)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nInstalacion cancelada.")
        sys.exit(1)
    except Exception as exc:
        # No imprimir SQL ni valores de conexion si el servidor devuelve un error.
        import MySQLdb
        if isinstance(exc, MySQLdb.Error):
            print("MySQL rechazo la operacion (codigo " + str(exc.args[0]) +
                  "). Compruebe servicio, permisos, usuario y contrasena en Workbench. No se restablecen cuentas.")
        elif isinstance(exc, ValueError):
            print(str(exc))
        else:
            print("Error de configuracion (" + type(exc).__name__ + "). Revise archivos y permisos.")
        sys.exit(1)
