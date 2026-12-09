"""Permisos de pruebas opcionales: no necesitan un servidor MySQL real."""
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from scripts import local_setup


class FakeMySQLError(Exception):
    pass


@pytest.fixture(autouse=True)
def fake_mysql():
    with patch.dict("sys.modules", {"MySQLdb": SimpleNamespace(Error=FakeMySQLError)}):
        yield


def test_declined_does_not_grant():
    with patch.object(local_setup, "yes", return_value=False), patch.object(local_setup, "provision_local") as grant:
        assert local_setup.optional_test_grants({}) is False
        grant.assert_not_called()


def test_successful_optional_grant():
    with patch.object(local_setup, "yes", return_value=True), patch.object(local_setup, "provision_local") as grant:
        assert local_setup.optional_test_grants({}) is True
        grant.assert_called_once_with({}, tests_only=True)


def test_1410_can_continue_with_warning(capsys):
    with patch.object(local_setup, "yes", side_effect=[True, True]), patch.object(
            local_setup, "provision_local", side_effect=FakeMySQLError(1410, "private")):
        assert local_setup.optional_test_grants({}) is False
    output = capsys.readouterr().out
    assert "1410" in output and "VERIFICAR.bat" in output
    assert "private" not in output


def test_optional_failure_can_stop_on_request():
    with patch.object(local_setup, "yes", side_effect=[True, False]), patch.object(
            local_setup, "provision_local", side_effect=FakeMySQLError(1410)):
        with pytest.raises(ValueError, match="decision del usuario"):
            local_setup.optional_test_grants({})


def test_optional_account_mismatch_can_continue():
    with patch.object(local_setup, "yes", side_effect=[True, True]), patch.object(
            local_setup, "provision_local", side_effect=ValueError("account mismatch")):
        assert local_setup.optional_test_grants({}) is False
