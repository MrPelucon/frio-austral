from pathlib import Path
from unittest.mock import patch

from dotenv import dotenv_values

from friotrack.certificate_signing import load_private_key
from scripts.local_setup import BACKEND_ENV, new_env


def test_new_local_installation_generates_individual_signing_and_mfa_keys(tmp_path, monkeypatch):
    config = tmp_path / "proyecto" / ".env"
    config.parent.mkdir()
    example = BACKEND_ENV.with_name(".env.example")
    config.with_name(".env.example").write_bytes(example.read_bytes())
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "perfil"))
    with patch("builtins.input", return_value=""), patch("scripts.local_setup.getpass", return_value=""):
        new_env(config)
    values = dotenv_values(config)
    key = Path(values["FRIOTRACK_CERTIFICATE_SIGNING_KEY_FILE"])
    assert not key.is_relative_to(config.parent)
    assert load_private_key(key)
    assert len(values["MFA_ENCRYPTION_KEY"]) >= 32
    assert values["MFA_ENCRYPTION_KEY"] != values["DJANGO_SECRET_KEY"]
