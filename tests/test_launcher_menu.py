"""Pruebas del menú sin iniciar servidores ni modificar una base de datos."""
from unittest.mock import Mock

import pytest

from scripts import launcher_menu as menu


def run(root, answers, failures=()):
    calls, messages = [], []
    values = iter(answers)

    def invoke(args):
        calls.append(args)
        return 3 if args[0] in failures else 0

    assert menu.run_menu(root, invoke, lambda _: next(values), messages.append) == 0
    return calls, messages


@pytest.mark.parametrize("choice,expected", [
    ("2", ["--detectar"]), ("4", ["--preparar"]), ("5", ["--migrar"]),
    ("7", ["--demo"]), ("8", ["--verificar"]), ("9", ["--inicializar"]),
    ("10", ["--simular"]), ("11", ["--perfiles"]),
])
def test_direct_options(tmp_path, choice, expected):
    calls, _ = run(tmp_path, [choice, "0"])
    assert calls == [expected]


@pytest.mark.parametrize("target,expected", [("1", "existente"), ("2", "demo")])
def test_diagnostic_mode(tmp_path, target, expected):
    calls, _ = run(tmp_path, ["6", target, "0"])
    assert calls == [["--diagnosticar", expected]]


def test_existing_configuration_is_used_without_migrating(tmp_path):
    for folder in ("backend", "frontend"):
        (tmp_path / folder).mkdir()
        (tmp_path / folder / ".env").touch()
    calls, _ = run(tmp_path, ["1", "0"])
    assert calls == [["--existente"]]


def test_no_implicit_demo_fallback(tmp_path):
    calls, _ = run(tmp_path, ["1", "n", "0"])
    assert calls == []


def test_guided_installation(tmp_path):
    calls, _ = run(tmp_path, ["3", "s", "s", "s", "0"])
    assert calls == [["--detectar"], ["--preparar"], ["--migrar"],
                     ["--inicializar"], ["--existente"]]


def test_guided_installation_optional_accounts_and_start(tmp_path):
    calls, _ = run(tmp_path, ["3", "s", "n", "n", "0"])
    assert calls == [["--detectar"], ["--preparar"], ["--migrar"]]


def test_guided_installation_cancelled(tmp_path):
    calls, _ = run(tmp_path, ["3", "n", "0"])
    assert calls == [["--detectar"]]


@pytest.mark.parametrize("failed,answers,expected", [
    ("--detectar", ["3", "0"], ["--detectar"]),
    ("--preparar", ["3", "s", "0"], ["--detectar", "--preparar"]),
    ("--migrar", ["3", "s", "0"], ["--detectar", "--preparar", "--migrar"]),
    ("--inicializar", ["3", "s", "s", "0"], ["--detectar", "--preparar", "--migrar", "--inicializar"]),
])
def test_failure_stops_chain(tmp_path, failed, answers, expected):
    calls, messages = run(tmp_path, answers, [failed])
    assert calls == [[arg] for arg in expected]
    assert any("código 1" in msg for msg in messages)


def test_invalid_options_do_not_execute_commands(tmp_path):
    calls, _ = run(tmp_path, ["bad", "6", "bad", "0"])
    assert calls == []


@pytest.mark.parametrize("error", [EOFError, KeyboardInterrupt])
def test_closed_console(tmp_path, error):
    invoke = Mock()
    assert menu.run_menu(tmp_path, invoke, Mock(side_effect=error), Mock()) == 0
    invoke.assert_not_called()


def test_execution_uses_separate_python_process(tmp_path, monkeypatch):
    subprocess_run = Mock(return_value=Mock(returncode=7))
    monkeypatch.setattr(menu.subprocess, "run", subprocess_run)
    assert menu.execute(tmp_path, ["--existente"]) == 7
    subprocess_run.assert_called_once_with([menu.sys.executable, "-u", "-m", "scripts.iniciar", "--existente"],
                                           cwd=tmp_path, check=False)
