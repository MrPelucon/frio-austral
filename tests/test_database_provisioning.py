"""Pruebas SQL simuladas: sin servidor, datos ni credenciales reales."""
import sys
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest

from scripts.database import provisioning as p


class DriverError(Exception):
    pass


@pytest.fixture(autouse=True)
def driver(monkeypatch):
    monkeypatch.setitem(sys.modules, "MySQLdb", SimpleNamespace(Error=DriverError))


def config(**changes):
    return dict(DB_ENGINE="mysql", DB_NAME="frio_austral", DB_USER="frio_app",
                DB_PASSWORD="fake-password", **changes)


def connection():
    conn = MagicMock()
    cursor = conn.cursor.return_value.__enter__.return_value
    return conn, cursor


def statements(cursor):
    return [call.args[0] for call in cursor.execute.call_args_list]


@pytest.mark.parametrize("version,kind", [("8.0.11", p.MySQLAdapter), ("8.4.5", p.MySQLAdapter),
                                          ("10.11.11-MariaDB", p.MariaDBAdapter)])
def test_adapter_selection(version, kind):
    engine = "mariadb" if "MariaDB" in version else "mysql"
    assert isinstance(p.select_adapter(engine, version), kind)


@pytest.mark.parametrize("engine,version", [("mysql", "5.7.44"), ("mariadb", "10.4.32-MariaDB")])
def test_unsupported_server(engine, version):
    with pytest.raises(ValueError):
        p.select_adapter(engine, version)


@pytest.mark.parametrize("row,expected", [(None, r"frio\_austral"),
    (("partial_revokes", "OFF"), r"frio\_austral"), (("partial_revokes", "ON"), "frio_austral")])
def test_mysql_grant_pattern(row, expected):
    cursor = MagicMock()
    cursor.fetchone.return_value = row
    p.MySQLAdapter().grant(cursor, "frio_austral", "frio_app", "localhost")
    assert statements(cursor)[-1] == f"GRANT ALL PRIVILEGES ON `{expected}`.* TO %s@%s"
    assert cursor.execute.call_args.args[1] == ("frio_app", "localhost")


def test_mariadb_does_not_query_mysql_variable():
    cursor = MagicMock()
    p.MariaDBAdapter().grant(cursor, "frio_austral", "frio_app", "127.0.0.1")
    assert statements(cursor) == [r"GRANT ALL PRIVILEGES ON `frio\_austral`.* TO %s@%s"]


@pytest.mark.parametrize("changes", [dict(DB_HOST="remote.example"), dict(DB_USER="root"),
    dict(DB_NAME="mysql"), dict(DB_NAME="test_frio"), dict(DB_NAME="bad;drop"),
    dict(DB_NAME="a" * 44), dict(DB_USER="a" * 33)])
def test_invalid_targets(changes):
    data = config()
    data.update(changes)
    with pytest.raises(ValueError):
        p.checked_configuration(data)


@pytest.mark.parametrize("identity", ["frio_app@%", "root@localhost", "frio_app@remote"])
def test_account_must_be_local_and_dedicated(monkeypatch, identity):
    app, cursor = connection()
    cursor.fetchone.return_value = (identity,)
    monkeypatch.setattr(p, "connect_application", Mock(return_value=app))
    with pytest.raises(ValueError):
        p.effective_account(config())
    app.close.assert_called_once()


def test_create_and_grant_new_mariadb_account(monkeypatch):
    admin, cursor = connection()
    cursor.fetchall.return_value = []
    cursor.fetchone.return_value = (0,)
    monkeypatch.setattr(p, "server_version", Mock(return_value=("mariadb", "10.11.11-MariaDB")))
    monkeypatch.setattr(p, "effective_account", Mock(side_effect=[DriverError(1045), "127.0.0.1"]))
    app = Mock()
    monkeypatch.setattr(p, "connect_application", Mock(return_value=app))
    result = p.provision(admin, config(), include_tests=True)
    sql = statements(cursor)
    assert "CREATE USER IF NOT EXISTS %s@%s IDENTIFIED BY %s" in sql
    assert "CREATE DATABASE IF NOT EXISTS `frio_austral` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci" in sql
    assert r"GRANT ALL PRIVILEGES ON `frio\_austral`.* TO %s@%s" in sql
    assert r"GRANT ALL PRIVILEGES ON `test\_frio\_austral`.* TO %s@%s" in sql
    assert not any("ALTER USER" in s or "DROP " in s or " ON *.*" in s for s in sql)
    assert result.database_granted and result.tests_granted
    app.close.assert_called_once()


def test_existing_account_wrong_password_is_not_reset(monkeypatch):
    admin, cursor = connection()
    cursor.fetchall.return_value = [("localhost",)]
    monkeypatch.setattr(p, "server_version", Mock(return_value=("mysql", "8.4.5")))
    monkeypatch.setattr(p, "effective_account", Mock(side_effect=DriverError(1045)))
    with pytest.raises(ValueError, match="ya existe"):
        p.provision(admin, config())
    assert not any(s.startswith(("CREATE", "GRANT", "ALTER")) for s in statements(cursor))


def test_network_error_does_not_create_account(monkeypatch):
    admin, cursor = connection()
    monkeypatch.setattr(p, "server_version", Mock(return_value=("mysql", "8.4.5")))
    monkeypatch.setattr(p, "effective_account", Mock(side_effect=DriverError(2003)))
    with pytest.raises(DriverError):
        p.provision(admin, config())
    cursor.execute.assert_not_called()


def test_existing_account_is_reused(monkeypatch):
    admin, cursor = connection()
    monkeypatch.setattr(p, "server_version", Mock(return_value=("mariadb", "10.11.11-MariaDB")))
    monkeypatch.setattr(p, "effective_account", Mock(return_value="localhost"))
    monkeypatch.setattr(p, "connect_application", Mock(return_value=Mock()))
    result = p.provision(admin, config())
    assert not any(s.startswith("CREATE USER") for s in statements(cursor))
    assert result.database_granted and not result.tests_granted


def test_existing_test_schema_blocks_changes(monkeypatch):
    admin, cursor = connection()
    cursor.fetchone.return_value = (1,)
    monkeypatch.setattr(p, "server_version", Mock(return_value=("mariadb", "10.11.11-MariaDB")))
    with pytest.raises(ValueError, match="ya existe"):
        p.provision(admin, config(), include_tests=True)
    assert not any(s.startswith(("CREATE", "GRANT")) for s in statements(cursor))


def test_tests_only_never_grants_main_database(monkeypatch):
    admin, cursor = connection()
    cursor.fetchone.return_value = (0,)
    monkeypatch.setattr(p, "server_version", Mock(return_value=("mariadb", "10.11.11-MariaDB")))
    monkeypatch.setattr(p, "effective_account", Mock(return_value="localhost"))
    result = p.provision(admin, config(), tests_only=True)
    assert not any(s.startswith("CREATE") for s in statements(cursor))
    assert statements(cursor)[-1] == r"GRANT ALL PRIVILEGES ON `test\_frio\_austral`.* TO %s@%s"
    assert not result.database_granted and result.tests_granted


@pytest.mark.parametrize("tables,allowed", [([], True), ([("django_migrations",)], True),
                                           ([("other_app",)], False)])
def test_migration_target(monkeypatch, tables, allowed):
    app, cursor = connection()
    cursor.fetchall.return_value = tables
    monkeypatch.setattr(p, "connect_application", Mock(return_value=app))
    monkeypatch.setattr(p, "server_version", Mock(return_value=("mariadb", "10.11.11-MariaDB")))
    if allowed:
        assert p.check_migration_target(config())[0] == "mariadb"
    else:
        with pytest.raises(ValueError, match="sin historial Django"):
            p.check_migration_target(config())
    app.close.assert_called_once()
