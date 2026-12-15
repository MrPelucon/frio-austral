"""Integración real en servidores desechables de CI. Nunca usa backend/.env."""
import os
import secrets
import subprocess
import sys
import time

from pathlib import Path


def configuration():
    if (os.environ.get("GITHUB_ACTIONS") != "true"
            or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted"
            or os.environ.get("FRIO_SQL_CI") != "1"):
        raise RuntimeError("Ejecute solo en el contenedor desechable de GitHub Actions.")
    if Path("backend/.env").exists():
        raise RuntimeError("No se admite un backend/.env existente en CI.")
    if os.environ.get("FRIO_CI_ENGINE") not in {"mysql", "mariadb"}:
        raise RuntimeError("Motor de CI no válido.")
    return {
        "DB_ENGINE": os.environ["FRIO_CI_ENGINE"],
        "DB_HOST": "127.0.0.1",
        "DB_PORT": "33306",
        "DB_NAME": "qa_frio_" + secrets.token_hex(5),
        "DB_USER": "qa_app_" + secrets.token_hex(5),
        "DB_PASSWORD": secrets.token_urlsafe(32) + "Aa1!",
        "DB_SSL_CA": "",
    }


def admin_connection(config):
    import MySQLdb
    from scripts.database.connection import connect_server
    for attempt in range(90):
        try:
            return connect_server(host=config["DB_HOST"], port=config["DB_PORT"],
                                  user="frio_ci_admin", password=os.environ["FRIO_CI_ADMIN_PASSWORD"])
        except MySQLdb.Error:
            if attempt == 89:
                raise RuntimeError("El servidor SQL desechable no aceptó la conexión administrativa.") from None
            time.sleep(2)


def exercise_sql(admin, config):
    import MySQLdb
    from scripts.database.connection import connect_application, server_version
    from scripts.database.detector import probe_port
    from scripts.database.provisioning import check_migration_target, provision
    engine, version = server_version(admin)
    assert engine == config["DB_ENGINE"], "Motor real distinto al esperado"
    greeting = probe_port(config["DB_PORT"], timeout=3)
    assert greeting.engine == engine and greeting.version, "Saludo SQL no reconocido"
    print(f"Servidor autenticado: {engine} {version}", flush=True)

    result = provision(admin, config, include_tests=True)
    assert result.database_granted and result.tests_granted
    provision(admin, config, include_tests=True)  # Idempotencia: mismo usuario y esquema.
    try:
        provision(admin, dict(config, DB_PASSWORD=secrets.token_urlsafe(32)))
    except ValueError:
        pass
    else:
        raise AssertionError("Se aceptó una contraseña incorrecta para una cuenta existente.")

    app = connect_application(config)
    try:
        with app.cursor() as cursor:
            cursor.execute("SELECT CURRENT_USER(), DATABASE()")
            account, schema = cursor.fetchone()
            assert account.split("@")[0] == config["DB_USER"] and schema == config["DB_NAME"]
            cursor.execute("SELECT DEFAULT_COLLATION_NAME FROM information_schema.schemata WHERE schema_name=%s",
                           (config["DB_NAME"],))
            assert cursor.fetchone()[0] == "utf8mb4_unicode_ci"
    finally:
        app.close()

    # Detecta permisos que se escapen al tratar '_' como comodín.
    other = config["DB_NAME"].replace("_", "x")
    with admin.cursor() as cursor:
        cursor.execute("CREATE DATABASE " + chr(96) + other + chr(96))
    try:
        app = connect_application(dict(config, DB_NAME=other))
    except MySQLdb.Error as exc:
        assert exc.args[0] == 1044, "Se esperaba una denegación de permisos sobre otro esquema."
    else:
        app.close()
        raise AssertionError("La cuenta de aplicación tiene permisos sobre otro esquema.")
    assert check_migration_target(config)[0] == engine
    print("OK: detector, aprovisionamiento repetible, collation, contraseña y alcance de permisos.", flush=True)


def django_environment(config):
    # Solo la cuenta dedicada entra al proceso Django; no se hereda la clave administrativa.
    env = {key: val for key, val in os.environ.items()
           if key not in {"FRIO_CI_ADMIN_PASSWORD", "ROOT_TEST_PASSWORD"} and not key.startswith(("DB_", "DJANGO_", "MFA_", "FRIOTRACK_"))}
    env.update(config, DJANGO_DEBUG="1", DJANGO_SECRET_KEY=secrets.token_urlsafe(64),
               MFA_ENCRYPTION_KEY=secrets.token_urlsafe(48),
               DJANGO_ALLOWED_HOSTS="localhost,127.0.0.1,testserver",
               CORS_ALLOWED_ORIGINS="http://127.0.0.1:5173", DJANGO_SETTINGS_MODULE="core.settings")
    return env


def exercise_django(config):
    env = django_environment(config)
    for args in (
        ["check"],
        ["migrate", "--noinput"],
        ["migrate", "--check"],
        ["makemigrations", "--check", "--dry-run"],
        ["test", "tracker", "api", "monitoring", "incidents", "accounts", "fleet", "--noinput", "--verbosity", "2"],
    ):
        subprocess.run([sys.executable, "manage.py", *args], env=env, check=True)
    print("OK: migraciones y regresiones Django en el motor real.", flush=True)


def exercise_demo(admin, config):
    from scripts.database.demo_external import (
        new_profile, ensure_unused, create_identity, verify_identity,
    )
    from scripts.database.provisioning import provision
    profile = new_profile(config["DB_ENGINE"], config["DB_PORT"])
    ensure_unused(admin, profile["config"])
    provision(admin, profile["config"], include_tests=True)
    create_identity(profile)
    assert verify_identity(profile)[0] == config["DB_ENGINE"]
    env = django_environment(profile["config"])
    env["FRIOTRACK_DEMO_MODE"] = "1"
    subprocess.run([sys.executable, "manage.py", "migrate", "--noinput"], env=env, check=True)
    script = (
        "from accounts.management.commands.bootstrap_local import is_empty, initialize_accounts; "
        "from scripts.database.demo_external import DEMO_PASSWORD, USERS; "
        "from django.contrib.auth import get_user_model; "
        "from tracker.models import Truck; "
        "assert is_empty(); "
        "initialize_accounts(DEMO_PASSWORD, DEMO_PASSWORD, DEMO_PASSWORD); "
        "assert all(get_user_model().objects.get(username=name).check_password(DEMO_PASSWORD) for name in USERS); "
        "assert Truck.objects.count() == 35"
    )
    subprocess.run([sys.executable, "manage.py", "shell", "-c", script], env=env, check=True)
    assert verify_identity(profile)[0] == config["DB_ENGINE"]
    print("OK: demo aislada, tres cuentas iniciales, 35 camiones e identidad persistente.", flush=True)


def main():
    config = configuration()
    admin = admin_connection(config)
    try:
        exercise_sql(admin, config)
        exercise_demo(admin, config)
    finally:
        admin.close()
    exercise_django(config)


if __name__ == "__main__":
    main()
