"""Regresiones del aprovisionamiento con conexiones MySQL simuladas."""
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
import pytest
from scripts import local_setup as setup
from scripts.mysql_guard import ServerIdentity


class MysqlError(Exception):
    pass


def identity(host="localhost"):
    return ServerIdentity("frio_app@" + host, "server-a", "test", 3306, None, "8.4")


@pytest.fixture
def provision():
    config = {"DB_NAME":"frio_austral","DB_USER":"frio_app","DB_PASSWORD":"secret-test-only"}
    admin = MagicMock()
    cur = admin.cursor.return_value.__enter__.return_value
    cur.fetchone.side_effect = [("root@localhost","server-a","test",3306,None,"8.4"), (0,)]
    cur.fetchall.return_value = [("localhost","N")]
    fake = SimpleNamespace(Error=MysqlError, connect=MagicMock(return_value=admin))
    with patch.dict("sys.modules", {"MySQLdb":fake}), patch("builtins.input", return_value="root"), patch.object(
        setup,"getpass",return_value="root-test-only"), patch.object(setup,"validate_local"), patch.object(
        setup,"verify_application_account",return_value=identity()) as verify, patch.object(setup,"yes",return_value=False) as yes:
        yield config,cur,verify,yes


def statements(cur):
    return [call.args[0] for call in cur.execute.call_args_list]


def test_existing_account_no_reset_when_authentication_works(provision):
    cfg,cur,verify,yes=provision
    setup.provision_local(cfg)
    assert not any(q.startswith(("ALTER USER","CREATE USER")) for q in statements(cur))
    assert any(q.startswith("GRANT ALL PRIVILEGES") for q in statements(cur))
    assert verify.call_args.kwargs == {"server_uuid":"server-a","database":True}
    yes.assert_not_called()


def test_missing_account_created_and_checked_before_grant(provision):
    cfg,cur,verify,yes=provision
    cur.fetchall.side_effect=[[],[("localhost","N")],[("localhost","N")]]
    verify.side_effect=[MysqlError(1045),identity(),identity()]
    setup.provision_local(cfg)
    sql=statements(cur)
    assert sum(q.startswith("SELECT Host, account_locked") for q in sql)==3
    assert next(i for i,q in enumerate(sql) if q.startswith("CREATE USER")) < next(i for i,q in enumerate(sql) if q.startswith("GRANT"))
    assert verify.call_count==3


def test_create_not_visible_stops_before_grant(provision):
    cfg,cur,verify,yes=provision
    cur.fetchall.side_effect=[[],[]]
    verify.side_effect=MysqlError(1045)
    with pytest.raises(ValueError,match="no aparece"):
        setup.provision_local(cfg)
    assert not any(q.startswith("GRANT") for q in statements(cur))


def test_wrong_password_requires_explicit_confirmation(provision):
    cfg,cur,verify,yes=provision
    verify.side_effect=MysqlError(1045)
    with pytest.raises(ValueError,match="Se conserva"):
        setup.provision_local(cfg)
    assert not any(q.startswith(("ALTER USER","GRANT")) for q in statements(cur))


def test_confirmed_reset_reauthenticates_before_grant(provision):
    cfg,cur,verify,yes=provision
    yes.return_value=True
    verify.side_effect=[MysqlError(1045),identity(),identity()]
    setup.provision_local(cfg)
    assert verify.call_count==3
    assert any(q.startswith("ALTER USER") for q in statements(cur))
    assert any(q.startswith("GRANT") for q in statements(cur))


def test_tests_only_never_resets_password(provision):
    cfg,cur,verify,yes=provision
    verify.side_effect=MysqlError(1045)
    with pytest.raises(ValueError,match="1045"):
        setup.provision_local(cfg,tests_only=True)
    yes.assert_not_called()
    assert not any(q.startswith(("ALTER USER","CREATE USER","GRANT")) for q in statements(cur))


def test_locked_account_not_changed(provision):
    cfg,cur,verify,yes=provision
    cur.fetchall.return_value=[("localhost","Y")]
    verify.side_effect=MysqlError(1045)
    with pytest.raises(ValueError,match="bloqueada"):
        setup.provision_local(cfg)
    assert not any(q.startswith(("ALTER USER","GRANT")) for q in statements(cur))


def test_grant_to_effective_loopback_account(provision):
    cfg,cur,verify,yes=provision
    cur.fetchall.return_value=[("localhost","N"),("127.0.0.1","N")]
    verify.return_value=identity("127.0.0.1")
    setup.provision_local(cfg,tests_only=True)
    grant=next(c for c in cur.execute.call_args_list if c.args[0].startswith("GRANT"))
    assert grant.args[1]==("frio_app","127.0.0.1")
    assert "test" in grant.args[0]
    assert not any(q.startswith(("CREATE","ALTER","DROP")) for q in statements(cur))


def test_ambiguous_accounts_not_reset(provision):
    cfg,cur,verify,yes=provision
    cur.fetchall.return_value=[("localhost","N"),("127.0.0.1","N")]
    verify.side_effect=MysqlError(1045)
    with pytest.raises(ValueError,match="Resuelva"):
        setup.provision_local(cfg)
    yes.assert_not_called()
    assert not any(q.startswith(("ALTER USER","CREATE USER","GRANT")) for q in statements(cur))


def test_server_mismatch_stops_before_any_write(provision):
    cfg,cur,verify,yes=provision
    verify.side_effect=ValueError("servidores MySQL diferentes")
    with pytest.raises(ValueError,match="servidores"):
        setup.provision_local(cfg)
    assert not any(q.startswith(("ALTER USER","CREATE USER","GRANT","CREATE DATABASE")) for q in statements(cur))


def test_effective_account_change_after_grant_is_not_reported_as_success(provision):
    cfg,cur,verify,yes=provision
    verify.side_effect=[identity(),identity("127.0.0.1")]
    with pytest.raises(ValueError,match="cuenta efectiva cambio"):
        setup.provision_local(cfg)
