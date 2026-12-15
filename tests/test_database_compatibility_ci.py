"""Comprueba que la integración no utiliza configuraciones o credenciales reales."""
import pytest

from scripts.database import compatibility_ci as ci


@pytest.fixture
def hosted(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv("RUNNER_ENVIRONMENT", "github-hosted")
    monkeypatch.setenv("FRIO_SQL_CI", "1")
    monkeypatch.setenv("FRIO_CI_ENGINE", "mysql")


@pytest.mark.parametrize("key,value", [
    ("GITHUB_ACTIONS", "false"),
    ("RUNNER_ENVIRONMENT", "self-hosted"),
    ("FRIO_SQL_CI", "0"),
    ("FRIO_CI_ENGINE", "sqlite"),
])
def test_rejects_wrong_execution_context(hosted, monkeypatch, key, value):
    monkeypatch.setenv(key, value)
    with pytest.raises(RuntimeError):
        ci.configuration()


def test_rejects_existing_env(hosted, tmp_path):
    (tmp_path / "backend").mkdir()
    (tmp_path / "backend" / ".env").write_text("DB_PASSWORD=private")
    with pytest.raises(RuntimeError, match="backend/.env"):
        ci.configuration()


@pytest.mark.parametrize("engine", ["mysql", "mariadb"])
def test_config_is_local_and_unique(hosted, monkeypatch, engine):
    monkeypatch.setenv("FRIO_CI_ENGINE", engine)
    monkeypatch.setenv("DB_HOST", "server.example")
    monkeypatch.setenv("DB_PASSWORD", "real-secret")
    first, second = ci.configuration(), ci.configuration()
    assert first["DB_ENGINE"] == engine
    assert first["DB_HOST"] == "127.0.0.1" and first["DB_PORT"] == "33306"
    assert first["DB_NAME"].startswith("qa_frio_")
    assert first["DB_USER"].startswith("qa_app_")
    assert first["DB_PASSWORD"] != "real-secret"
    assert first["DB_NAME"] != second["DB_NAME"]
    assert first["DB_USER"] != second["DB_USER"]


def test_child_uses_only_dedicated_sql_credentials(hosted, monkeypatch):
    for name in ("DB_PASSWORD", "FRIO_CI_ADMIN_PASSWORD", "ROOT_TEST_PASSWORD",
                 "DJANGO_SECRET_KEY", "MFA_ENCRYPTION_KEY", "FRIOTRACK_MAILBOX"):
        monkeypatch.setenv(name, "never-inherit")
    data = ci.configuration()
    env = ci.django_environment(data)
    assert env["DB_PASSWORD"] == data["DB_PASSWORD"]
    assert env["DJANGO_DEBUG"] == "1"
    assert env["DJANGO_SECRET_KEY"] != env["MFA_ENCRYPTION_KEY"]
    assert "FRIO_CI_ADMIN_PASSWORD" not in env and "ROOT_TEST_PASSWORD" not in env
    assert "FRIOTRACK_MAILBOX" not in env
    assert "never-inherit" not in env.values()
