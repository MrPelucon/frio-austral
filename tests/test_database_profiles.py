"""Pruebas de persistencia con un sustituto de DPAPI; no es cifrado real."""
from io import StringIO

import pytest
from dotenv import dotenv_values

from scripts.database import profiles, secret_storage


def fake_protect(data, *, decrypt=False):
    if decrypt:
        if not data.startswith(b"sealed:"):
            raise OSError("private error")
        return data[7:][::-1]
    return b"sealed:" + data[::-1]


def parse(data):
    return dotenv_values(stream=StringIO(data.decode("utf-8")), interpolate=False)


def test_password_roundtrip_and_legacy():
    encrypted = secret_storage.seal_password("secreto-local", fake_protect)
    assert encrypted.startswith(secret_storage.PREFIX)
    assert "secreto-local" not in encrypted
    assert secret_storage.resolve_password(encrypted, fake_protect) == "secreto-local"
    assert secret_storage.resolve_password("legacy", fake_protect) == "legacy"


@pytest.mark.parametrize("value", ["dpapi:v1:!!!", "dpapi:v1:YWJj", "dpapi:v1:"])
def test_bad_password_ciphertext_is_safe(value):
    with pytest.raises(ValueError, match="No se pudo recuperar") as exc:
        secret_storage.resolve_password(value, fake_protect)
    assert "private error" not in str(exc.value)


@pytest.mark.parametrize("name", ["../outside", "a/b", "a.b", "CON", "LPT1", "", "x" * 65])
def test_unsafe_profile_name(tmp_path, name):
    with pytest.raises(ValueError):
        profiles.profile_path(tmp_path, name)


def test_profile_roundtrip_and_no_overwrite(tmp_path):
    profiles.save_profile(tmp_path, "Laragon", b"DB_PASSWORD=secret", fake_protect)
    path = profiles.profile_path(tmp_path, "laragon")
    assert b"DB_PASSWORD=secret" not in path.read_bytes()
    assert profiles.list_profiles(tmp_path) == ["laragon"]
    assert profiles.load_profile(tmp_path, "LARAGON", fake_protect) == b"DB_PASSWORD=secret"
    with pytest.raises(ValueError):
        profiles.save_profile(tmp_path, "laragon", b"different", fake_protect)
    assert profiles.load_profile(tmp_path, "laragon", fake_protect) == b"DB_PASSWORD=secret"


def test_restore_creates_encrypted_backup(tmp_path):
    env = tmp_path / "backend" / ".env"
    env.parent.mkdir()
    env.write_bytes(b"old")
    profiles.save_profile(tmp_path, "xampp", b"new", fake_protect)
    backup = profiles.restore_profile(tmp_path, "xampp", env, lambda data: None, fake_protect)
    assert env.read_bytes() == b"new"
    assert profiles.load_profile(tmp_path, backup, fake_protect) == b"old"


def test_validation_failure_preserves_current_file(tmp_path):
    env = tmp_path / ".env"
    env.write_bytes(b"old")
    profiles.save_profile(tmp_path, "bad", b"new", fake_protect)
    def reject(data):
        raise ValueError("invalid")
    with pytest.raises(ValueError):
        profiles.restore_profile(tmp_path, "bad", env, reject, fake_protect)
    assert env.read_bytes() == b"old"
    assert profiles.list_profiles(tmp_path) == ["bad"]


def test_password_upgrade_preserves_other_variables():
    data = b"# comment\r\nDB_PASSWORD='test-only'\r\nDB_NAME=frio\r\n"
    changed = profiles.protect_env_password(data, parse, fake_protect)
    assert b"test-only" not in changed
    assert changed.startswith(b"# comment\r\n")
    assert changed.endswith(b"DB_NAME=frio\r\n")
    assert secret_storage.resolve_password(parse(changed)["DB_PASSWORD"], fake_protect) == "test-only"
    assert profiles.protect_env_password(changed, parse, fake_protect) == changed


def test_duplicate_password_assignment_rejected():
    with pytest.raises(ValueError):
        profiles.protect_env_password(b"DB_PASSWORD=one\nDB_PASSWORD=two\n", parse, fake_protect)


def test_project_identity_isolated(tmp_path):
    assert profiles.project_key(tmp_path / "a") != profiles.project_key(tmp_path / "b")


@pytest.mark.parametrize("data", [
    b'DB_PASSWORD="primera\\nsegunda"\n',
    b"DB_PASSWORD='primera\nsegunda'\n",
    b"DB_PASSWORD=plain\nDB_PASSWORD=dpapi:v1:YWJj\n",
])
def test_ambiguous_password_assignment_never_upgraded(data):
    with pytest.raises(ValueError):
        profiles.protect_env_password(data, parse, fake_protect)
