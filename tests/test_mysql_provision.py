"""Regresiones del aprovisionamiento; conexiones y errores MySQL simulados."""
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
import pytest
from scripts import local_setup as setup


class MysqlError(Exception):
    pass


@pytest.fixture
def provision():
    config = {"DB_NAME":"frio_austral","DB_USER":"frio_app","DB_PASSWORD":"secret-test-only"}
    admin = MagicMock()
    cur = admin.cursor.return_value.__enter__.return_value
    cur.fetchone.side_effect = [("root@localhost","test",3306), ("N",), (0,)]
    fake = SimpleNamespace(Error=MysqlError, connect=MagicMock(return_value=admin))
    with patch.dict("sys.modules", {"MySQLdb":fake}), patch("builtins.input", return_value="root"), patch.object(
        setup,"getpass",return_value="root-test-only"), patch.object(setup,"validate_local"), patch.object(
        setup,"verify_application_account") as verify, patch.object(setup,"connect") as app, patch.object(setup,"yes",return_value=False) as yes:
        yield config,cur,verify,app,yes


def statements(cur):
    return [call.args[0] for call in cur.execute.call_args_list]


def test_existing_account_no_reset_when_authentication_works(provision):
    cfg,cur,verify,app,yes=provision
    setup.provision_local(cfg)
    assert not any(q.startswith(("ALTER USER","CREATE USER")) for q in statements(cur))
    assert any(q.startswith("GRANT ALL PRIVILEGES") for q in statements(cur))
    yes.assert_not_called()


def test_missing_account_created_and_checked_before_grant(provision):
    cfg,cur,verify,app,yes=provision
    cur.fetchone.side_effect=[("root@localhost","test",3306),None,("N",),(0,)]
    setup.provision_local(cfg)
    sql=statements(cur)
    assert sum(q.startswith("SELECT account_locked") for q in sql)==2
    assert next(i for i,q in enumerate(sql) if q.startswith("CREATE USER")) < next(i for i,q in enumerate(sql) if q.startswith("GRANT"))
    verify.assert_called_once_with(cfg,"frio_app")


def test_create_not_visible_stops_before_grant(provision):
    cfg,cur,verify,app,yes=provision
    cur.fetchone.side_effect=[("root@localhost","test",3306),None,None]
    with pytest.raises(ValueError,match="no aparece"):
        setup.provision_local(cfg)
    verify.assert_not_called()
    assert not any(q.startswith("GRANT") for q in statements(cur))


def test_wrong_password_requires_explicit_confirmation(provision):
    cfg,cur,verify,app,yes=provision
    verify.side_effect=MysqlError(1045)
    with pytest.raises(ValueError,match="Se conserva"):
        setup.provision_local(cfg)
    assert not any(q.startswith(("ALTER USER","GRANT")) for q in statements(cur))


def test_confirmed_reset_reauthenticates_before_grant(provision):
    cfg,cur,verify,app,yes=provision
    yes.return_value=True
    verify.side_effect=[MysqlError(1045),None]
    setup.provision_local(cfg)
    assert verify.call_count==2
    assert any(q.startswith("ALTER USER") for q in statements(cur))
    assert any(q.startswith("GRANT") for q in statements(cur))


def test_tests_only_never_resets_password(provision):
    cfg,cur,verify,app,yes=provision
    verify.side_effect=MysqlError(1045)
    with pytest.raises(ValueError,match="1045"):
        setup.provision_local(cfg,tests_only=True)
    yes.assert_not_called()
    assert not any(q.startswith(("ALTER USER","CREATE USER","GRANT")) for q in statements(cur))


def test_locked_account_not_changed(provision):
    cfg,cur,verify,app,yes=provision
    cur.fetchone.side_effect=[("root@localhost","test",3306),("Y",)]
    with pytest.raises(ValueError,match="bloqueada"):
        setup.provision_local(cfg)
    verify.assert_not_called()
    assert not any(q.startswith(("ALTER USER","GRANT")) for q in statements(cur))
