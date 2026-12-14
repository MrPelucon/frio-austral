"""Comprueba el resumen de logs y la persistencia sin un servidor real."""
from types import SimpleNamespace

import pytest

from scripts.database.diagnostic_log import save_report, summarize_log


@pytest.mark.parametrize("line,expected", [
    ("Address already in use", "Puerto"),
    ("Access denied for user secret-user password=SECRET", "autenticación"),
    ("Permission denied", "permisos"),
    ("Data Dictionary initialization failed", "InnoDB"),
    ("unknown variable 'secret-value'", "Opciones"),
])
def test_log_is_summarized_without_raw_text(tmp_path, line, expected):
    log = tmp_path / "mysql.log"
    log.write_text(line, encoding="utf-8")
    result = " ".join(summarize_log(log))
    assert expected in result
    assert line not in result
    assert "SECRET" not in result and "secret-user" not in result


def test_missing_log(tmp_path):
    assert summarize_log(tmp_path / "missing.log") == []


def test_only_tail_is_read(tmp_path):
    log = tmp_path / "mysql.log"
    log.write_bytes(b"Access denied" + b"x" * 65536)
    assert summarize_log(log) == []


def test_report_replaces_previous_and_leaves_no_temp_files(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    path = save_report([SimpleNamespace(level="ERROR", message="previous")])
    assert "previous" in path.read_text(encoding="utf-8")
    assert save_report([SimpleNamespace(level="OK", message="current")]) == path
    assert "previous" not in path.read_text(encoding="utf-8")
    assert "[OK] current" in path.read_text(encoding="utf-8")
    assert list(path.parent.iterdir()) == [path]
