"""Aprovisionamiento local, explícito e independiente del motor."""
from dataclasses import dataclass

from scripts.database.configuration import mysql_configuration
from scripts.database.connection import connect_application, server_version
from scripts.database.detector import supported_version
from scripts.local_policy import grant_pattern, safe_identifier

LOCAL_HOSTS = {"localhost", "127.0.0.1"}
AUTH_ERRORS = {1045, 1130, 1698}
COLLATION = "utf8mb4_unicode_ci"


class DatabaseAdapter:
    """SQL administrativo común; los identificadores se validan antes de interpolar."""

    def literal_schema(self, cursor, schema):
        raise NotImplementedError

    def create_database(self, cursor, schema):
        schema = safe_identifier(schema)
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {chr(96)}{schema}{chr(96)} "
                       f"CHARACTER SET utf8mb4 COLLATE {COLLATION}")

    def create_user(self, cursor, user, host, password):
        cursor.execute("CREATE USER IF NOT EXISTS %s@%s IDENTIFIED BY %s",
                       (safe_identifier(user), local_host(host), password))

    def grant(self, cursor, schema, user, host):
        pattern = self.literal_schema(cursor, safe_identifier(schema))
        cursor.execute(f"GRANT ALL PRIVILEGES ON {chr(96)}{pattern}{chr(96)}.* TO %s@%s",
                       (safe_identifier(user), local_host(host)))


class MySQLAdapter(DatabaseAdapter):
    def literal_schema(self, cursor, schema):
        # La variable existe desde MySQL 8.0.16; SHOW permite versiones anteriores.
        cursor.execute("SHOW GLOBAL VARIABLES WHERE Variable_name = 'partial_revokes'")
        row = cursor.fetchone()
        partial = row is not None and str(row[1]).upper() in {"ON", "1", "TRUE"}
        return grant_pattern(schema, partial)


class MariaDBAdapter(DatabaseAdapter):
    def literal_schema(self, cursor, schema):
        return grant_pattern(schema, False)


def local_host(host):
    if host not in LOCAL_HOSTS:
        raise ValueError("Solo se admiten cuentas locales, no hosts comodín.")
    return host


def select_adapter(engine, version):
    if not supported_version(version):
        raise ValueError("El servidor no cumple la versión mínima de Django 5.2.")
    if engine == "mysql":
        return MySQLAdapter()
    if engine == "mariadb":
        return MariaDBAdapter()
    raise ValueError("Motor no admitido para aprovisionamiento.")


@dataclass(frozen=True)
class ProvisioningResult:
    engine: str
    version: str
    account_host: str
    database_granted: bool
    tests_granted: bool


def checked_configuration(config):
    data = mysql_configuration(config)
    local_host(data["DB_HOST"])
    database = safe_identifier(data["DB_NAME"])
    user = safe_identifier(data["DB_USER"])
    if len(database) > 43 or len(user) > 32:
        raise ValueError("Base: máximo 43 caracteres; usuario: máximo 32.")
    if database.lower() == "test" or database.lower().startswith("test_"):
        raise ValueError("Use un esquema de aplicación distinto de los esquemas de pruebas.")
    return data


def effective_account(config):
    app = connect_application(config, database=False)
    try:
        with app.cursor() as cursor:
            cursor.execute("SELECT CURRENT_USER()")
            identity = cursor.fetchone()[0]
        username, _, host = identity.rpartition("@")
        if username != config["DB_USER"] or host not in LOCAL_HOSTS:
            raise ValueError("La cuenta efectiva no es la cuenta local dedicada configurada.")
        return host
    finally:
        app.close()


def provision(admin, config, *, tests_only=False, include_tests=False):
    """Usa una conexión administrativa autorizada; nunca cambia una clave existente."""
    import MySQLdb

    data = checked_configuration(config)
    db, user = data["DB_NAME"], data["DB_USER"]
    engine, version = server_version(admin)
    adapter = select_adapter(engine, version)
    with admin.cursor() as cursor:
        if tests_only or include_tests:
            cursor.execute("SELECT COUNT(*) FROM information_schema.schemata WHERE schema_name=%s",
                           ("test_" + db,))
            if cursor.fetchone()[0]:
                raise ValueError("El esquema de pruebas ya existe; revíselo manualmente antes de conceder permisos.")
        try:
            host = effective_account(data)
        except MySQLdb.Error as exc:
            if tests_only or not exc.args or exc.args[0] not in AUTH_ERRORS:
                raise
            # No crear una cuenta alternativa si ya existe el usuario con otra clave/host.
            cursor.execute("SELECT Host FROM mysql.user WHERE User=%s", (user,))
            if cursor.fetchall():
                raise ValueError("El usuario ya existe. Revise su clave y host; no se restablecerá.")
            adapter.create_user(cursor, user, data["DB_HOST"], data["DB_PASSWORD"])
            host = effective_account(data)
        if not tests_only:
            adapter.create_database(cursor, db)
            adapter.grant(cursor, db, user, host)
        if tests_only or include_tests:
            adapter.grant(cursor, "test_" + db, user, host)
    admin.commit()
    # DDL/GRANT pueden hacer commit implícito; no se intenta revertir eliminando datos.
    if not tests_only:
        app = connect_application(data)
        app.close()
    return ProvisioningResult(engine, version, host, not tests_only, tests_only or include_tests)


def check_migration_target(config):
    """Rechaza bases no vacías que no parezcan instalaciones Django."""
    data = checked_configuration(config)
    app = connect_application(data)
    try:
        engine, version = server_version(app)
        select_adapter(engine, version)
        with app.cursor() as cursor:
            cursor.execute("SELECT TABLE_NAME FROM information_schema.tables WHERE table_schema=%s",
                           (data["DB_NAME"],))
            tables = {row[0] for row in cursor.fetchall()}
        if tables and "django_migrations" not in tables:
            raise ValueError("La base contiene tablas sin historial Django. Revise la base manualmente.")
        return engine, version
    finally:
        app.close()
