"""Pruebas de clasificación SQL sin credenciales ni servidor."""
import pytest

from scripts.database.errors import ADVICE, format_sql_error, sql_code


@pytest.mark.parametrize("code", sorted(ADVICE))
def test_known_error_has_specific_action(code):
    message = format_sql_error(code)
    assert f"SQL {code}" in message
    assert ADVICE[code].category in message
    assert ADVICE[code].action in message


def test_unknown_error_has_safe_fallback():
    assert "no clasificado" in format_sql_error(9999)
    assert "desconocido" in format_sql_error(None)


def test_raw_exception_never_leaks_credentials():
    error = Exception(1045, "password=VERY_PRIVATE_SQL_SECRET")
    assert sql_code(error) == 1045
    assert "VERY_PRIVATE_SQL_SECRET" not in format_sql_error(sql_code(error))


def test_wrapped_driver_error():
    error = Exception("outer")
    error.__cause__ = Exception(2026, "certificate text")
    assert sql_code(error) == 2026


@pytest.mark.parametrize("value", [True, "1045", -1, 100000, None])
def test_invalid_code_is_not_printed(value):
    assert sql_code(Exception(value)) is None
    assert "desconocido" in format_sql_error(value)


def test_cycle_does_not_loop():
    error = Exception("no numeric code")
    error.__cause__ = error
    assert sql_code(error) is None
