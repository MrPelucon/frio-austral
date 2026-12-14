"""Pruebas de configuración y conexión sin un servidor real."""
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from scripts.database.configuration import django_database, mysql_configuration, parse_port
from scripts.database.connection import connect_application, server_version
from scripts.local_policy import validate_local


def config(**changes):
    return {
        "DB_ENGINE": "mysql", "DB_NAME": "frio_austral", "DB_USER": "frio_app",
        "DB_PASSWORD": "test-only", "DJANGO_DEBUG": "1",
        "DJANGO_SECRET_KEY": "s" * 60,
        "CORS_ALLOWED_ORIGINS": "http://127.0.0.1:5173",
        "DJANGO_ALLOWED_HOSTS": "127.0.0.1",
        **changes,
    }


@pytest.mark.parametrize("engine", ["mysql", "mariadb", "MariaDB", " MYSQL "])
def test_both_engines_use_django_mysql_backend(engine):
    data = config(DB_ENGINE=engine)
    validate_local(data)
    settings = django_database(data)
    assert settings["ENGINE"] == "django.db.backends.mysql"
    assert settings["HOST"] == "127.0.0.1"
    assert settings["PORT"] == "3306"
    assert settings["OPTIONS"]["charset"] == "utf8mb4"
    assert settings["OPTIONS"]["init_command"] == "SET sql_mode='STRICT_TRANS_TABLES'"


@pytest.mark.parametrize("port", ["0", "65536", "-1", "abc", "１２３"])
def test_invalid_port(port):
    with pytest.raises(ValueError, match="DB_PORT"):
        mysql_configuration(config(DB_PORT=port))


def test_custom_port_and_tls():
    data = config(DB_PORT="3307", DB_SSL_CA="ca.pem")
    assert parse_port(data["DB_PORT"]) == 3307
    settings = django_database(data)
    assert settings["OPTIONS"]["ssl"] == {"ca": "ca.pem"}
    assert settings["OPTIONS"]["ssl_mode"] == "VERIFY_IDENTITY"


@pytest.mark.parametrize("key", ["DB_NAME", "DB_USER", "DB_PASSWORD"])
def test_required_values(key):
    with pytest.raises(ValueError, match=key):
        mysql_configuration(config(**{key: ""}))


def test_rejects_unknown_engine():
    with pytest.raises(ValueError, match="DB_ENGINE"):
        mysql_configuration(config(DB_ENGINE="postgresql"))


def test_password_not_exposed_in_validation_error():
    with pytest.raises(ValueError) as exc:
        mysql_configuration(config(DB_PASSWORD=" confidential "))
    assert "confidential" not in str(exc.value)


@pytest.mark.parametrize("database", [True, False])
def test_direct_connection_uses_same_options(monkeypatch, database):
    driver = Mock()
    monkeypatch.setitem(sys.modules, "MySQLdb", SimpleNamespace(connect=driver))
    data = config(DB_ENGINE="mariadb", DB_PORT="3307", DB_SSL_CA="ca.pem")
    assert connect_application(data, database=database) is driver.return_value
    expected = dict(host="127.0.0.1", port=3307, user="frio_app",
                    passwd="test-only", connect_timeout=5, charset="utf8mb4",
                    ssl={"ca": "ca.pem"}, ssl_mode="VERIFY_IDENTITY")
    if database:
        expected["db"] = "frio_austral"
    driver.assert_called_once_with(**expected)


@pytest.mark.parametrize("version,engine", [
    ("8.4.5", "mysql"), ("10.11.11-MariaDB", "mariadb"),
    ("5.5.5-11.4.5-MariaDB", "mariadb"),
])
def test_detects_actual_server(version, engine):
    connection = Mock()
    cursor = connection.cursor.return_value
    cursor.__enter__ = Mock(return_value=cursor)
    cursor.__exit__ = Mock(return_value=False)
    cursor.fetchone.return_value = (version,)
    assert server_version(connection) == (engine, version)
    cursor.execute.assert_called_once_with("SELECT VERSION()")
