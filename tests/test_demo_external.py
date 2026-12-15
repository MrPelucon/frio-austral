"""Regresiones del modo de demostración; no accede a un servidor real."""
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest

from scripts.database import demo_external as demo


@pytest.mark.parametrize("engine", ["mysql", "mariadb"])
def test_default_accounts_and_unique_sql_identity(engine):
    first = demo.new_profile(engine, 3306)
    second = demo.new_profile(engine, 3306)
    assert demo.validate_profile(first) is first
    assert first["users"] == dict.fromkeys(demo.USERS, "DemoSegura123!")
    assert first["config"]["DB_ENGINE"] == engine
    assert first["config"]["DB_NAME"] != second["config"]["DB_NAME"]
    assert first["config"]["DB_PASSWORD"] != demo.DEMO_PASSWORD
    assert first["config"]["DB_USER"] != "root"


@pytest.mark.parametrize("key,value", [
    ("DB_NAME", "frio_austral"), ("DB_USER", "root"), ("DB_HOST", "remote.example"),
    ("DB_ENGINE", "sqlite"), ("DB_PORT", "0"),
])
def test_rejects_non_demo_target(key, value):
    profile = demo.new_profile("mysql", 3306)
    profile["config"][key] = value
    with pytest.raises(ValueError):
        demo.validate_profile(profile)


def endpoint(port, version, engine):
    return SimpleNamespace(port=port, version=version, engine=engine)


def test_selects_mariadb_without_mysql84(monkeypatch):
    maria = endpoint(3306, "10.11.11-MariaDB", "mariadb")
    monkeypatch.setattr(demo, "discover_endpoints", lambda ports: [maria])
    assert demo.choose_endpoint(read=Mock()) is maria


def test_explicit_port_does_not_fallback(monkeypatch):
    mysql = endpoint(3306, "8.4.5", "mysql")
    maria = endpoint(3310, "10.11.11-MariaDB", "mariadb")
    monkeypatch.setattr(demo, "discover_endpoints", lambda ports: [mysql, maria])
    assert demo.choose_endpoint([3310], read=Mock()) is maria
    with pytest.raises(RuntimeError):
        demo.choose_endpoint([3311], read=Mock())


def test_old_server_rejected(monkeypatch):
    monkeypatch.setattr(demo, "discover_endpoints",
                        lambda ports: [endpoint(3306, "10.4.32-MariaDB", "mariadb")])
    with pytest.raises(RuntimeError, match="compatible"):
        demo.choose_endpoint()


def test_multiple_servers_require_selection(monkeypatch):
    a = endpoint(3306, "8.0.40", "mysql")
    b = endpoint(3307, "11.4.5-MariaDB", "mariadb")
    monkeypatch.setattr(demo, "discover_endpoints", lambda ports: [a, b])
    assert demo.choose_endpoint(read=lambda prompt: "2") is b
    with pytest.raises(ValueError):
        demo.choose_endpoint(read=lambda prompt: "0")


def test_existing_profile_does_not_request_admin(tmp_path, monkeypatch):
    (tmp_path / "perfil.dpapi").touch()
    (tmp_path / "certificados.pem").touch()
    profile = demo.new_profile("mariadb", 3306)
    monkeypatch.setattr(demo, "read_profile", Mock(return_value=profile))
    verify = Mock()
    monkeypatch.setattr(demo, "verify_identity", verify)
    admin = Mock()
    monkeypatch.setattr(demo, "connect_server", admin)
    assert demo.prepare_demo(tmp_path, read=Mock(side_effect=AssertionError)) is profile
    verify.assert_called_once_with(profile)
    admin.assert_not_called()


def test_existing_profile_rejects_port_change(tmp_path, monkeypatch):
    (tmp_path / "perfil.dpapi").touch()
    profile = demo.new_profile("mysql", 3306)
    monkeypatch.setattr(demo, "read_profile", Mock(return_value=profile))
    with pytest.raises(ValueError, match="puerto guardado"):
        demo.prepare_demo(tmp_path, [3307])


@pytest.mark.parametrize("rows", [(1, 0), (0, 1)])
def test_existing_schema_or_account_never_adopted(rows):
    admin = MagicMock()
    cursor = admin.cursor.return_value.__enter__.return_value
    cursor.fetchone.side_effect = [(v,) for v in rows]
    with pytest.raises(ValueError, match="ya existe"):
        demo.ensure_unused(admin, demo.new_profile("mysql", 3306)["config"])


def test_identity_must_be_unique_and_match(monkeypatch):
    import sys
    monkeypatch.setitem(sys.modules, "MySQLdb", SimpleNamespace(Error=RuntimeError))
    profile = demo.new_profile("mariadb", 3306)
    conn = MagicMock()
    cursor = conn.cursor.return_value.__enter__.return_value
    monkeypatch.setattr(demo, "connect_application", Mock(return_value=conn))
    monkeypatch.setattr(demo, "server_version", Mock(return_value=("mariadb", "10.11.11-MariaDB")))
    cursor.fetchall.return_value = ((profile["identity"],),)
    assert demo.verify_identity(profile)[0] == "mariadb"
    cursor.fetchall.return_value = (("unknown",),)
    with pytest.raises(ValueError, match="identidad"):
        demo.verify_identity(profile)
    assert conn.close.call_count == 2


def test_cancellation_does_not_connect(tmp_path, monkeypatch):
    monkeypatch.setattr(demo, "choose_endpoint", lambda *args: endpoint(3306, "8.0.40", "mysql"))
    admin = Mock()
    monkeypatch.setattr(demo, "connect_server", admin)
    with pytest.raises(ValueError, match="cancelada"):
        demo.prepare_demo(tmp_path, read=lambda prompt: "n")
    admin.assert_not_called()
    assert not (tmp_path / "perfil.dpapi").exists()
