"""Mensajes SQL seguros: nunca reproducen el texto devuelto por el servidor."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Advice:
    category: str
    action: str


ADVICE = {
    1040: Advice("Límite de conexiones", "Cierre conexiones innecesarias y revise max_connections."),
    1044: Advice("Permisos insuficientes sobre la base", "Revise los permisos del usuario dedicado; use --preparar si procede."),
    1045: Advice("Autenticación rechazada", "Revise usuario, contraseña y host autorizado en backend/.env. No restablezca cuentas automáticamente."),
    1049: Advice("Base de datos inexistente", "Compruebe DB_NAME; use --preparar para crear una base dedicada."),
    1054: Advice("Columna desconocida", "Revise las migraciones pendientes y la versión del esquema."),
    1064: Advice("Sintaxis SQL rechazada", "Compruebe el motor, la versión y la instrucción administrativa o migración."),
    1130: Advice("Host no autorizado", "Compruebe la cuenta local y el host permitido en el servidor."),
    1142: Advice("Operación SQL sin permisos", "Revise los permisos necesarios sobre el esquema dedicado."),
    1146: Advice("Tabla inexistente", "Compruebe la base seleccionada y ejecute --migrar previa copia de seguridad."),
    1193: Advice("Variable SQL desconocida", "Compruebe la versión del motor y la compatibilidad de las opciones."),
    1205: Advice("Espera de bloqueo agotada", "Revise transacciones y sesiones activas antes de reintentar."),
    1213: Advice("Interbloqueo", "Revise las transacciones concurrentes y reintente la operación completa cuando sea seguro."),
    1251: Advice("Autenticación incompatible", "Actualice el controlador y revise el plugin de autenticación del usuario."),
    1273: Advice("Collation no reconocida", "Compruebe el motor y la collation; no convierta bases existentes sin respaldo."),
    1698: Advice("Autenticación local rechazada", "Revise el plugin de autenticación y la cuenta dedicada."),
    2002: Advice("Conexión local no disponible", "Inicie el servidor y compruebe DB_HOST, DB_PORT y el método de conexión."),
    2003: Advice("Servidor TCP inaccesible", "Inicie MySQL/MariaDB y compruebe el puerto con --detectar."),
    2005: Advice("Host desconocido", "Revise DB_HOST; el instalador local admite localhost o 127.0.0.1."),
    2006: Advice("Conexión perdida", "Revise el servicio y sus registros; compruebe los límites de conexión."),
    2013: Advice("Conexión interrumpida", "Revise el servicio y sus registros antes de reintentar."),
    2026: Advice("Error TLS", "Revise DB_SSL_CA, el certificado y el nombre del servidor. No desactive la verificación."),
    2059: Advice("Plugin de autenticación no disponible", "Actualice mysqlclient y revise el plugin del servidor."),
    2061: Advice("Autenticación requiere conexión segura", "Revise TLS y el plugin de autenticación; no reduzca la seguridad."),
    3159: Advice("El servidor exige transporte seguro", "Configure una CA válida y TLS en la conexión."),
}
UNKNOWN = Advice("Error SQL no clasificado", "Ejecute --diagnosticar existente o demo y revise el registro local del servidor.")


def sql_code(error):
    """Recupera únicamente códigos enteros de excepciones SQL y sus causas."""
    seen = set()
    while error is not None and id(error) not in seen:
        seen.add(id(error))
        args = getattr(error, "args", ())
        if args and type(args[0]) is int and 1000 <= args[0] <= 9999:
            return args[0]
        error = getattr(error, "__cause__", None)
    return None


def describe_sql(code):
    return ADVICE.get(code, UNKNOWN)


def format_sql_error(code):
    advice = describe_sql(code)
    label = str(code) if type(code) is int and 1000 <= code <= 9999 else "desconocido"
    return f"[ERROR SQL {label}] {advice.category}. {advice.action}"
