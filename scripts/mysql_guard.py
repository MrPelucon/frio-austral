"""Guardas del instalador y verificador local, sin operaciones destructivas."""
from dataclasses import dataclass
from scripts.local_policy import safe_identifier


@dataclass(frozen=True)
class ServerIdentity:
    account: str
    uuid: str
    hostname: str
    port: int
    database: str | None
    version: str

    @property
    def host(self):
        return self.account.rpartition("@")[2]


def inspect_connection(connection):
    with connection.cursor() as cur:
        cur.execute("SELECT CURRENT_USER(), @@server_uuid, @@hostname, @@port, DATABASE(), VERSION()")
        return ServerIdentity(*cur.fetchone())


def assert_application(identity, user, *, uuid=None, database=None):
    if identity.account not in (user + "@localhost", user + "@127.0.0.1"):
        raise ValueError("La cuenta efectiva no es una cuenta dedicada local. Revise CURRENT_USER(); no se concedieron permisos.")
    if uuid is not None and identity.uuid != uuid:
        raise ValueError("Las conexiones administrativa y de aplicacion corresponden a servidores MySQL diferentes.")
    if database is not None and identity.database != database:
        raise ValueError("La conexion no corresponde a la base de aplicacion configurada.")
    return identity


def test_schema(database):
    safe_identifier(database)
    if database.lower().startswith("test_") or len(database) > 43:
        raise ValueError("Use una base principal dedicada, sin prefijo test_ y de hasta 43 caracteres.")
    return safe_identifier("test_" + database)


def select_recovery_host(accounts):
    """No adivinar cual cuenta modificar cuando hay dos identidades locales."""
    if len(accounts) > 1:
        raise ValueError("Hay cuentas localhost y 127.0.0.1. Resuelva la autenticacion manualmente; no se modificaron claves.")
    host = next(iter(accounts), "localhost")
    if accounts.get(host) == "Y":
        raise ValueError("La cuenta de aplicacion esta bloqueada; no se desbloquea automaticamente.")
    return host


def assert_test_schema_absent(connection, name):
    # Solo lectura. Django crea la base de pruebas; no borrar una preexistente.
    with connection.cursor() as cur:
        cur.execute("SELECT SCHEMA_NAME FROM INFORMATION_SCHEMA.SCHEMATA WHERE LOWER(SCHEMA_NAME)=LOWER(%s)", (name,))
        if cur.fetchone() is not None:
            raise ValueError("Ya existe la base de pruebas " + name + ". Revise y respalde su contenido; VERIFICAR no la borrara.")
