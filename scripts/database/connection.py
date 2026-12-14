"""Conexiones directas mediante el mismo controlador que utiliza Django."""
from scripts.database.configuration import client_options, mysql_configuration, parse_port


def connect_server(*, host, port, user, password, database=None, ssl_ca="", timeout=5):
    import MySQLdb

    options = client_options({"DB_SSL_CA": ssl_ca})
    options.update(host=host, port=parse_port(port), user=user,
                   passwd=password, connect_timeout=timeout)
    if database is not None:
        options["db"] = database
    return MySQLdb.connect(**options)


def connect_application(config, database=True):
    config = mysql_configuration(config)
    return connect_server(
        host=config["DB_HOST"], port=config["DB_PORT"],
        user=config["DB_USER"], password=config["DB_PASSWORD"],
        database=config["DB_NAME"] if database else None,
        ssl_ca=config["DB_SSL_CA"],
    )


def server_version(connection):
    """Identifica el motor real sin depender de la herramienta de administración."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT VERSION()")
        version = str(cursor.fetchone()[0])
    engine = "mariadb" if "mariadb" in version.lower() else "mysql"
    return engine, version
