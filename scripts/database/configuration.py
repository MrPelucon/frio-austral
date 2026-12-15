"""Configuración común de MySQL y MariaDB, sin dependencias de Django."""
from scripts.database.secret_storage import resolve_password

MYSQL_ENGINES = frozenset({"mysql", "mariadb"})


def normalize_engine(value):
    return (value or "mysql").strip().lower()


def parse_port(value):
    value = str("3306" if value is None or value == "" else value)
    if not value.isascii() or not value.isdecimal() or not 1 <= int(value) <= 65535:
        raise ValueError("DB_PORT debe ser un puerto entre 1 y 65535.")
    return int(value)


def required_value(config, key):
    value = config.get(key) or ""
    if not value.strip():
        raise ValueError(f"Configure {key} en backend/.env o en el entorno.")
    if value != value.strip():
        raise ValueError(f"{key} no debe tener espacios iniciales o finales.")
    return value


def mysql_configuration(config):
    """Normaliza los parámetros sin incluir valores privados en los errores."""
    engine = normalize_engine(config.get("DB_ENGINE"))
    if engine not in MYSQL_ENGINES:
        raise ValueError("DB_ENGINE debe ser mysql o mariadb.")
    return {
        "DB_ENGINE": engine,
        "DB_NAME": required_value(config, "DB_NAME"),
        "DB_USER": required_value(config, "DB_USER"),
        "DB_PASSWORD": resolve_password(required_value(config, "DB_PASSWORD")),
        "DB_HOST": (config.get("DB_HOST") or "127.0.0.1").strip() or "127.0.0.1",
        "DB_PORT": parse_port(config.get("DB_PORT")),
        "DB_SSL_CA": (config.get("DB_SSL_CA") or "").strip(),
    }


def client_options(config):
    """Opciones comunes de mysqlclient; conserva la verificación TLS existente."""
    options = {"charset": "utf8mb4"}
    ca = config.get("DB_SSL_CA")
    if ca:
        options.update(ssl={"ca": ca}, ssl_mode="VERIFY_IDENTITY")
    return options


def django_database(config):
    config = mysql_configuration(config)
    options = client_options(config)
    options["init_command"] = "SET sql_mode='STRICT_TRANS_TABLES'"
    return {
        "ENGINE": "django.db.backends.mysql",
        "NAME": config["DB_NAME"],
        "USER": config["DB_USER"],
        "PASSWORD": config["DB_PASSWORD"],
        "HOST": config["DB_HOST"],
        "PORT": str(config["DB_PORT"]),
        "OPTIONS": options,
        "CONN_MAX_AGE": 60,
        "CONN_HEALTH_CHECKS": True,
    }
