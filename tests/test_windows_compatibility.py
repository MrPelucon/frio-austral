"""Pruebas reales de Windows, aisladas de configuraciones del usuario."""
import os
from pathlib import Path
import subprocess
import sys

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Requiere Windows real")


def test_dpapi_roundtrip_and_tamper(tmp_path):
    from scripts.database.secret_storage import seal_password, resolve_password
    from scripts.database.profiles import save_profile, load_profile
    value = "Clave temporal de integración !"
    sealed = seal_password(value)
    assert value not in sealed
    assert resolve_password(sealed) == value
    with pytest.raises(ValueError):
        resolve_password("dpapi:v1:YWJj")
    save_profile(tmp_path, "prueba", b"DB_PASSWORD=test-only")
    assert load_profile(tmp_path, "prueba") == b"DB_PASSWORD=test-only"


def test_windows_exclusive_lock(tmp_path):
    from scripts.demo_profile import exclusive
    with exclusive(tmp_path):
        with pytest.raises(RuntimeError):
            with exclusive(tmp_path):
                pytest.fail("Se adquirió un bloqueo ya ocupado")
    with exclusive(tmp_path):
        pass


def test_bat_help_and_detection(tmp_path):
    root = Path(__file__).resolve().parents[1]
    env = dict(os.environ, LOCALAPPDATA=str(tmp_path))
    for arg, expected in (("--ayuda", "--existente"), ("--detectar", "127.0.0.1")):
        completed = subprocess.run(
            ["cmd.exe", "/d", "/c", "INICIAR.bat", arg], cwd=root, env=env,
            stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8",
            errors="replace", timeout=180,
        )
        assert completed.returncode == 0, completed.stdout + completed.stderr
        assert expected in completed.stdout
