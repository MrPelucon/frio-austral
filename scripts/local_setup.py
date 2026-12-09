"""Configuracion local interactiva. Conserva .env; recuperacion de cuenta solo con confirmacion."""
from getpass import getpass
from pathlib import Path
import os
import secrets
import sys
from scripts.mysql_guard import inspect_connection, assert_application, test_schema, select_recovery_host, assert_test_schema_absent
from scripts.local_policy import safe_identifier, render_env, write_new, grant_pattern, validate_local, validate_frontend, mysql_port, mysql_error_action, mysql_error_message

ROOT = Path(__file__).resolve().parents[1]
BACKEND_ENV = ROOT / "backend" / ".env"
FRONTEND_ENV = ROOT / "frontend" / ".env"


def yes(question):
    return input(question + " [s/N]: ").strip().lower() in {"s", "si", "sí"}


def read_config(path):
    from dotenv import dotenv_values
    return dotenv_values(path, interpolate=False)


def new_env(path):
    print("Configuracion inicial MySQL local. No se guardara la clave de root.")
    database = safe_identifier(input("Base de datos [frio_austral]: ").strip() or "frio_austral")
    user = safe_identifier(input("Usuario de aplicacion [frio_app]: ").strip() or "frio_app")
    test_schema(database)
    if len(user) > 32:
        raise ValueError("Usuario MySQL: maximo 32 caracteres.")
    port = input("Puerto MySQL [3306]: ").strip() or "3306"
    mysql_port(port)
    password = getpass("Clave MySQL de aplicacion (Enter para generar una aleatoria): ")
    if password:
        if len(password) < 12 or password.strip() != password or password != getpass("Repita la clave MySQL de aplicacion: "):
            raise ValueError("Use al menos 12 caracteres, sin espacios iniciales/finales, y confirme la clave.")
    else:
        password = secrets.token_urlsafe(32) + "Aa1!"
    updates = {"DJANGO_SECRET_KEY": secrets.token_urlsafe(64), "DB_ENGINE": "mysql",
               "DB_NAME": database, "DB_USER": user, "DB_PASSWORD": password,
               "DB_HOST": "127.0.0.1", "DB_PORT": port}
    contents = render_env(path.with_name(".env.example").read_text(encoding="utf-8"), updates)
    # Modo x: no sobrescribir, incluso si otro proceso crea el archivo.
    write_new(path, contents)
    print("Creado backend/.env. Conserve este archivo en privado.")


def connect(config, database=True):
    import MySQLdb
    options = dict(host=config.get("DB_HOST") or "127.0.0.1",
                   port=mysql_port(config.get("DB_PORT")), user=config["DB_USER"],
                   passwd=config["DB_PASSWORD"], connect_timeout=5, charset="utf8mb4")
    if database:
        options["db"] = config["DB_NAME"]
    if config.get("DB_SSL_CA"):
        options["ssl"] = {"ca": config["DB_SSL_CA"]}
        options["ssl_mode"] = "VERIFY_IDENTITY"
    return MySQLdb.connect(**options)


def local_accounts(cursor, user):
    cursor.execute("SELECT Host, account_locked FROM mysql.user WHERE User=%s AND Host IN ('localhost','127.0.0.1')", (user,))
    return dict(cursor.fetchall())


def verify_application_account(config, user, *, server_uuid=None, database=False):
    app = connect(config, database=database)
    try:
        return assert_application(inspect_connection(app), user, uuid=server_uuid,
                                  database=config["DB_NAME"] if database else None)
    finally:
        app.close()


def provision_local(config, tests_only=False):
    """Aprovisionar solo la cuenta efectiva local, sin eliminar cuentas ni bases."""
    import MySQLdb
    validate_local(config)
    db = safe_identifier(config["DB_NAME"])
    user = safe_identifier(config["DB_USER"])
    test_db = test_schema(db)
    if len(user) > 32:
        raise ValueError("Usuario MySQL: maximo 32 caracteres.")
    schema = test_db if tests_only else db
    print("Se aprovisionaran permisos dedicados sobre " + schema + ".")
    admin_name = input("Usuario administrador MySQL [root]: ").strip() or "root"
    admin_password = getpass("Contrasena administrativa MySQL (no se guarda): ")
    options = dict(host=config.get("DB_HOST") or "127.0.0.1",
        port=mysql_port(config.get("DB_PORT")), user=admin_name, passwd=admin_password,
        connect_timeout=5, charset="utf8mb4")
    if config.get("DB_SSL_CA"):
        options["ssl"] = {"ca": config["DB_SSL_CA"]}
        options["ssl_mode"] = "VERIFY_IDENTITY"
    connection = MySQLdb.connect(**options)
    del admin_password, options
    try:
        connection.autocommit(True)
        admin = inspect_connection(connection)
        print(f"Conexion administrativa: {admin.account} en {admin.hostname}:{admin.port} (UUID {admin.uuid})")
        with connection.cursor() as cur:
            accounts = local_accounts(cur, user)
            try:
                identity = verify_application_account(config, user, server_uuid=admin.uuid)
            except MySQLdb.Error as exc:
                if exc.args[0] != 1045:
                    raise
                if tests_only:
                    raise ValueError("Autenticacion de aplicacion rechazada (1045); repare la cuenta principal antes de conceder permisos de pruebas.") from None
                host = select_recovery_host(accounts)
                if host not in accounts:
                    print("Creando cuenta dedicada " + user + "@" + host + ".")
                    cur.execute("CREATE USER %s@%s IDENTIFIED BY %s", (user, host, config["DB_PASSWORD"]))
                else:
                    print("La cuenta existe, pero MySQL rechazo su autenticacion (1045).")
                    print("Solo autorice el cambio si la cuenta es exclusiva de Frio-Austral.")
                    if not yes("Restablecer SOLO la clave de " + user + "@" + host + " con la clave actual de backend/.env"):
                        raise ValueError("Se conserva la cuenta. Corrija su clave en backend/.env o revise la autenticacion.") from None
                    cur.execute("ALTER USER %s@%s IDENTIFIED BY %s", (user, host, config["DB_PASSWORD"]))
                if host not in local_accounts(cur, user):
                    raise ValueError("La cuenta no aparece en mysql.user del mismo servidor; no se ejecutara GRANT.")
                identity = verify_application_account(config, user, server_uuid=admin.uuid)
                if identity.host != host:
                    raise ValueError("La autenticacion selecciono otra cuenta local; no se ejecutara GRANT.")
            if identity.host not in local_accounts(cur, user):
                raise ValueError("La cuenta efectiva no aparece en mysql.user; no se ejecutara GRANT.")
            if not tests_only:
                cur.execute("CREATE DATABASE IF NOT EXISTS " + chr(96) + db + chr(96)
                            + " CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci")
            cur.execute("SELECT @@GLOBAL.partial_revokes")
            pattern = grant_pattern(schema, bool(cur.fetchone()[0]))
            cur.execute("GRANT ALL PRIVILEGES ON " + chr(96) + pattern + chr(96)
                        + ".* TO %s@%s", (user, identity.host))
            print("Permisos concedidos sobre " + schema + " a " + identity.account + ".")
        verified = verify_application_account(config, user, server_uuid=admin.uuid, database=True)
        if verified.account != identity.account:
            raise ValueError("La cuenta efectiva cambio durante el aprovisionamiento. Revise los permisos.")
    finally:
        connection.close()


def optional_test_grants(config):
    """Los permisos de pruebas nunca invalidan una conexion principal correcta."""
    import MySQLdb
    if not yes("Aprovisionar permisos de pruebas MySQL (requiere administrador local)"):
        print("Permisos de pruebas omitidos. VERIFICAR.bat requiere configurarlos aparte.")
        return False
    try:
        provision_local(config, tests_only=True)
    except (MySQLdb.Error, ValueError) as exc:
        if isinstance(exc, MySQLdb.Error):
            code = exc.args[0]
            print("ADVERTENCIA: No se concedieron permisos de pruebas (codigo " + str(code) + ").")
            print(mysql_error_message(code))
        else:
            print("ADVERTENCIA: No se concedieron permisos de pruebas. Revise la cuenta efectiva y la configuracion local.")
        print("La conexion principal funciona. VERIFICAR.bat puede fallar hasta resolver los permisos.")
        if not yes("Continuar la instalacion sin aprovisionar permisos de pruebas"):
            raise ValueError("Instalacion detenida por decision del usuario; configure los permisos y reintente.") from None
        return False
    print("Permisos de pruebas concedidos.")
    return True


def main():
    import MySQLdb
    if not BACKEND_ENV.exists():
        new_env(BACKEND_ENV)
    else:
        print("backend/.env existente: se conserva sin cambios.")
    config = effective_backend_config()
    validate_local(config)
    try:
        identity = verify_application_account(config, config["DB_USER"], database=True)
        print(f"Conexion MySQL de aplicacion correcta: {identity.account} / {identity.database} / UUID {identity.uuid}.")
    except MySQLdb.Error as exc:
        code = exc.args[0]
        print("Conexion MySQL no disponible (codigo " + str(code) + ").")
        print(mysql_error_message(code))
        if mysql_error_action(code) == "stop":
            raise ValueError("Corrija la conexion antes de aprovisionar usuarios o bases.")
        if not yes("Crear base y cuenta local si faltan y conceder permisos dedicados"):
            raise ValueError("Prepare la base y el usuario con MySQL Workbench; vuelva a ejecutar SETUP.")
        provision_local(config)
        identity = verify_application_account(config, config["DB_USER"], database=True)
        print(f"Conexion MySQL de aplicacion correcta: {identity.account} / {identity.database} / UUID {identity.uuid}.")
    if not FRONTEND_ENV.exists():
        write_new(FRONTEND_ENV, FRONTEND_ENV.with_name(".env.example").read_text(encoding="utf-8"))
    else:
        print("frontend/.env existente: se conserva sin cambios.")
    check_frontend()
    optional_test_grants(config)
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
    password = config.get("DB_PASSWORD")
    if password is not None and password.strip() != password:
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


def diagnostic(*, for_tests=False):
    """Diagnostico de solo lectura; no imprime variables de entorno ni secretos."""
    config = effective_backend_config()
    validate_local(config)
    schema = test_schema(config["DB_NAME"])
    connection = connect(config)
    try:
        identity = assert_application(inspect_connection(connection), config["DB_USER"], database=config["DB_NAME"])
        print(f"MySQL: {identity.version} | servidor {identity.hostname}:{identity.port} | UUID {identity.uuid}")
        print(f"Cuenta efectiva: {identity.account} | base: {identity.database}")
        print("Base de pruebas esperada: " + schema)
        if for_tests:
            assert_test_schema_absent(connection, schema)
            print("No se detecto una base de pruebas preexistente. Django comprobara los permisos al crearla.")
    finally:
        connection.close()


def run_cli():
    args = sys.argv[1:]
    if not args:
        main()
    elif args == ["--diagnostico"]:
        diagnostic()
    elif args == ["--verificar-pruebas"]:
        diagnostic(for_tests=True)
    elif args == ["--permisos-pruebas"]:
        config = effective_backend_config()
        validate_local(config)
        verify_application_account(config, config["DB_USER"], database=True)
        if not optional_test_grants(config):
            return 1
    else:
        raise ValueError("Opciones: --diagnostico, --verificar-pruebas, --permisos-pruebas.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(run_cli())
    except (KeyboardInterrupt, EOFError):
        print("\nInstalacion cancelada.")
        sys.exit(1)
    except Exception as exc:
        # No imprimir SQL ni valores de conexion si el servidor devuelve un error.
        # El controlador puede faltar; no ocultar el error original importandolo otra vez.
        mysql_module = sys.modules.get("MySQLdb")
        if mysql_module is not None and isinstance(exc, mysql_module.Error):
            print("MySQL rechazo la operacion (codigo " + str(exc.args[0]) + ").")
            print(mysql_error_message(exc.args[0]))
            print("No se cambian claves de cuentas existentes sin confirmacion expresa.")
        elif isinstance(exc, ValueError):
            print(str(exc))
        else:
            print("Error de configuracion (" + type(exc).__name__ + "). Revise archivos y permisos.")
        sys.exit(1)
