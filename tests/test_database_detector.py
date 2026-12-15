"""Pruebas del inventario local; no requieren MySQL ni Windows."""
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock

import pytest

from scripts.database import detector
from scripts.database import discovery_cli
from scripts.database.configuration import parse_port


class Stream(BytesIO):
    def recv(self, size):
        return self.read(min(size, 3))


def greeting(version):
    payload = b"\x0a" + version.encode("ascii") + b"\0"
    payload += b"\x01\0\0\0" + b"12345678" + b"\0" + b"\xff\xf7"
    return len(payload).to_bytes(3, "little") + b"\0" + payload


@pytest.mark.parametrize("version,engine,compatible", [
    ("8.0.10", "mysql", False),
    ("8.0.11", "mysql", True),
    ("8.4.5", "mysql", True),
    ("5.7.44", "mysql", False),
    ("10.4.32-MariaDB", "mariadb", False),
    ("10.5.0-MariaDB", "mariadb", True),
    ("5.5.5-10.11.11-MariaDB", "mariadb", True),
    ("11.4.5-MariaDB", "mariadb", True),
])
def test_version_and_handshake(version, engine, compatible):
    assert detector.handshake_version(Stream(greeting(version))) == version
    assert detector.version_details(version)[0] == engine
    assert detector.supported_version(version) is compatible


@pytest.mark.parametrize("payload", [
    b"HTTP/1.1 200 OK\r\n", b"\x00\x00\x00\x00",
    b"\xff\xff\xff\x00", greeting("not-a-version"),
    greeting("8.4.5").replace(b"\x0a", b"\x09", 1),
])
def test_non_mysql_handshake(payload):
    assert detector.handshake_version(Stream(payload)) is None


def test_truncated_handshake():
    with pytest.raises(EOFError):
        detector.handshake_version(Stream(greeting("8.4.5")[:-4]))


def test_closed_port(monkeypatch):
    connect = Mock(side_effect=ConnectionRefusedError())
    monkeypatch.setattr(detector.socket, "create_connection", connect)
    assert detector.probe_port(3306).status == "sin respuesta TCP"
    connect.assert_called_once_with(("127.0.0.1", 3306), timeout=0.5)


def test_open_non_database_port(monkeypatch):
    stream = Mock()
    stream.__enter__ = Mock(return_value=stream)
    stream.__exit__ = Mock(return_value=False)
    stream.recv.side_effect = TimeoutError()
    monkeypatch.setattr(detector.socket, "create_connection", Mock(return_value=stream))
    assert detector.probe_port(3306).status == "TCP abierto; motor no identificado"
    stream.send.assert_not_called()
    stream.sendall.assert_not_called()


def test_ports_are_unique_and_local(monkeypatch):
    probe = Mock(side_effect=lambda port: detector.Endpoint(port, "test"))
    monkeypatch.setattr(detector, "probe_port", probe)
    assert [item.port for item in detector.discover_endpoints(["3306", "3310", 3310])] == [
        3306, 3307, 3308, 3310,
    ]


@pytest.mark.parametrize("port", [0, "0", "65536", "-1", "abc"])
def test_invalid_extra_port(port):
    with pytest.raises(ValueError):
        parse_port(port)


def test_installation_dedup_and_kind(tmp_path, monkeypatch):
    folder = tmp_path / "bin"
    folder.mkdir()
    server = folder / "mysqld.exe"
    client = folder / "mysql.exe"
    server.touch()
    client.touch()
    monkeypatch.setattr(detector.shutil, "which", lambda name, path: str(server) if name == "mysqld.exe" else None)
    monkeypatch.setattr(detector, "registered_services", lambda: [("MySQL", server)])
    monkeypatch.setattr(detector, "installation_patterns", lambda env: [folder])
    items = detector.discover_installations({"PATH": ""})
    assert [(item.path, item.kind) for item in items] == [(server, "servidor"), (client, "cliente")]


def test_service_command_extracts_only_executable():
    assert detector.service_executable('"/tmp/My SQL/mysqld.exe" --defaults-file=x') == Path("/tmp/My SQL/mysqld.exe")
    assert detector.service_executable("/tmp/mariadbd.exe --service") == Path("/tmp/mariadbd.exe")
    assert detector.service_executable('"/tmp/other.exe" mysqld.exe') is None


def test_report_does_not_authenticate_by_default(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(discovery_cli, "discover_installations", lambda: [])
    monkeypatch.setattr(discovery_cli, "configured_port", lambda root: 3310)
    endpoints = Mock(return_value=[detector.Endpoint(3310, "saludo", "10.11.11-MariaDB", "mariadb")])
    monkeypatch.setattr(discovery_cli, "discover_endpoints", endpoints)
    check = Mock()
    monkeypatch.setattr(discovery_cli, "check_configured_connection", check)
    assert discovery_cli.report(tmp_path) == 0
    endpoints.assert_called_once_with([3310])
    check.assert_not_called()
    assert "10.11.11-MariaDB" in capsys.readouterr().out


def test_explicit_authentication_failure_is_nonzero(monkeypatch, tmp_path):
    monkeypatch.setattr(discovery_cli, "discover_installations", lambda: [])
    monkeypatch.setattr(discovery_cli, "configured_port", lambda root: None)
    monkeypatch.setattr(discovery_cli, "discover_endpoints", lambda ports: [])
    monkeypatch.setattr(discovery_cli, "check_configured_connection", lambda root: False)
    assert discovery_cli.report(tmp_path, authenticate=True) == 1
