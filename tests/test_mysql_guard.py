"""Validacion de identidad y proteccion de la base de pruebas."""
from unittest.mock import MagicMock
import pytest
from scripts.mysql_guard import ServerIdentity, assert_application, assert_test_schema_absent, select_recovery_host, test_schema as schema_name


@pytest.mark.parametrize("host", ["localhost", "127.0.0.1"])
def test_local_identity(host):
    value = ServerIdentity("frio_app@" + host,"a","host",3306,"frio_austral","8.4")
    assert assert_application(value,"frio_app",uuid="a",database="frio_austral").host == host


@pytest.mark.parametrize("account,uuid,database", [
    ("frio_app@%","a","frio_austral"), ("root@localhost","a","frio_austral"),
    ("frio_app@localhost","b","frio_austral"), ("frio_app@localhost","a","other"),
])
def test_reject_wrong_identity(account,uuid,database):
    value = ServerIdentity(account,uuid,"host",3306,database,"8.4")
    with pytest.raises(ValueError):
        assert_application(value,"frio_app",uuid="a",database="frio_austral")


@pytest.mark.parametrize("database", ["test_frio", "TEST_frio", "mysql", "a"*44])
def test_reject_unsafe_test_schema(database):
    with pytest.raises(ValueError):
        schema_name(database)


def test_test_schema_name():
    assert schema_name("frio_austral") == "test_frio_austral"


def test_existing_schema_stops_without_writes():
    connection = MagicMock()
    cursor = connection.cursor.return_value.__enter__.return_value
    cursor.fetchone.return_value = ("test_frio_austral",)
    with pytest.raises(ValueError,match="Ya existe"):
        assert_test_schema_absent(connection,"test_frio_austral")
    assert cursor.execute.call_count == 1
    assert cursor.execute.call_args.args[0].startswith("SELECT")


def test_absent_schema_passes():
    connection = MagicMock()
    connection.cursor.return_value.__enter__.return_value.fetchone.return_value = None
    assert_test_schema_absent(connection,"test_frio_austral")


def test_recovery_host():
    assert select_recovery_host({}) == "localhost"
    assert select_recovery_host({"127.0.0.1":"N"}) == "127.0.0.1"
    with pytest.raises(ValueError):
        select_recovery_host({"localhost":"Y"})
    with pytest.raises(ValueError):
        select_recovery_host({"localhost":"N","127.0.0.1":"N"})
