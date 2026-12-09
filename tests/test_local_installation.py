"""Pruebas de las politicas puras del instalador; no acceden a MySQL."""
import pytest
from scripts.local_policy import (
    safe_identifier, dotenv_quote, render_env, grant_pattern, write_new,
    validate_local, validate_frontend,
)


@pytest.mark.parametrize("name", ["root", "mysql", "db;DROP", "db-name", "a%b", "a"*49])
def test_unsafe_sql_identifier(name):
    with pytest.raises(ValueError):
        safe_identifier(name)


def test_grant_pattern_escapes_underscore():
    assert grant_pattern("frio_austral", False) == r"frio\_austral"
    assert grant_pattern("test_frio_austral", True) == "test_frio_austral"


def test_dotenv_quoting_and_secret_preservation(tmp_path):
    value = "a' b\\c#!"
    assert dotenv_quote(value) == "'a\\' b\\\\c#!'"
    path = tmp_path / ".env"
    text = render_env("DB_PASSWORD=\nDB_NAME=frio\n", {"DB_PASSWORD":value})
    write_new(path, text)
    with pytest.raises(FileExistsError):
        write_new(path, "different")
    assert path.read_text() == text


@pytest.mark.parametrize("value", ["a\nb", "a\0b", "$"+"{OTHER}"])
def test_ambiguous_dotenv_values_rejected(value):
    with pytest.raises(ValueError):
        dotenv_quote(value)


def local_config():
    return {"DB_ENGINE":"mysql", "DB_HOST":"127.0.0.1", "DJANGO_DEBUG":"1",
            "DJANGO_SECRET_KEY":"s"*60,"DB_NAME":"frio_austral","DB_USER":"frio_app",
            "DB_PASSWORD":"test-only","CORS_ALLOWED_ORIGINS":"http://localhost:5173, http://127.0.0.1:5173",
            "DJANGO_ALLOWED_HOSTS":"localhost, 127.0.0.1"}


def test_valid_configuration():
    validate_local(local_config())
    validate_frontend({"VITE_API_BASE_URL":"http://127.0.0.1:8000"})


@pytest.mark.parametrize("changes", [{"DB_ENGINE":"sqlite"}, {"DB_HOST":"remote.example"},
    {"DB_USER":"root"}, {"DJANGO_DEBUG":"0"}, {"DJANGO_SECRET_KEY":"short"}, {"DB_PASSWORD":""},
    {"CORS_ALLOWED_ORIGINS":"http://localhost:5173"}, {"DJANGO_ALLOWED_HOSTS":"*"}])
def test_invalid_local_configuration(changes):
    with pytest.raises(ValueError):
        validate_local({**local_config(), **changes})


def test_frontend_requires_matching_origin():
    with pytest.raises(ValueError):
        validate_frontend({"VITE_API_BASE_URL":"http://localhost:8000"})
