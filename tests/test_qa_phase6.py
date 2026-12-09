"""Regresiones reproducibles sin MySQL ni red externa."""
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from unittest.mock import Mock
import pytest
from friotrack.security import validate_temperature, validate_credential_syntax
from friotrack.thermal_rules import average_temperature, route_episodes
from friotrack.http_bridge import DjangoTransport
from friotrack.transport_security import validate_base_url
from friotrack.storage import LocalStore
from friotrack.security import CryptoBox
from friotrack.sync import SyncManager
from qa.payment_contract import DemoOrder, verify_payment


def test_qa_u01_average():
    assert average_temperature([-22, -20, -18]) == -20
    assert average_temperature([-19.5]) == -19.5
    with pytest.raises(ValueError):
        average_temperature([])
    with pytest.raises(ValueError):
        average_temperature([float("nan")])


def test_qa_u02_credential_syntax():
    assert validate_credential_syntax("hernan", " clave ") == ("hernan", " clave ")
    for name, password in [("", "a"), ("nombre espacio", "a"), ("x"*151, "a"),
                           ("hernan", ""), ("hernan", "x"*257), ("hernan", "a\x00b")]:
        with pytest.raises(ValueError):
            validate_credential_syntax(name, password)


def test_huge_integer_rejected_without_overflow():
    with pytest.raises(ValueError):
        validate_temperature(10**400)


def test_missing_sensor_does_not_close_episode():
    start = datetime(2026, 11, 17, tzinfo=timezone.utc)
    stream = [(start+timedelta(minutes=i*5), -14) for i in range(5)]
    recovery = start+timedelta(minutes=25)
    stream.append((recovery, -20))
    assert route_episodes({"a": stream}, required_streams={"a","b"})[0][1] is None
    assert route_episodes({"a": stream, "b": [(start,-20)]})[0][1] is None
    assert route_episodes({"a": stream, "b": [(recovery,-20)]})[0][1] == recovery


def test_qa_i02_payment_response_mock():
    order = DemoOrder("ORD-DEMO", 15000)
    approved = {"order_id":"ORD-DEMO","amount":15000,"currency":"CLP",
                "status":"AUTHORIZED","response_code":0,"authorization_code":"DEMO-123"}
    gateway = Mock()
    gateway.commit.return_value = approved
    assert verify_payment(order, "DEMO-TOKEN", gateway)
    gateway.commit.assert_called_once_with("DEMO-TOKEN")
    for change in [{"amount":1},{"order_id":"OTRA"},{"status":"FAILED"},
                   {"response_code":-1},{"currency":"USD"},{"authorization_code":""}]:
        gateway.commit.return_value = {**approved, **change}
        assert not verify_payment(order, "DEMO-TOKEN", gateway)


def test_bad_ack_never_marks_sqlite(tmp_path):
    local = LocalStore(tmp_path/"qa.sqlite", CryptoBox(b"x"*32))
    uid = local.add_reading("R1","u1","T1",datetime.now(timezone.utc),-20,-42,-73)
    transport = Mock()
    transport.ping.return_value = True
    transport.send_reading.return_value = {"ack":"other"}
    manager = SyncManager(local, transport, "demo-token")
    assert manager.sync_once()["pending"] == 1
    assert local.pending_readings()[0]["id"] == uid
    transport.send_reading.return_value = {"ack":uid}
    assert manager.sync_once()["readings"] == 1
    assert len(local.pending_readings()) == 0
    local.db.close()


def test_redirect_never_sends_bearer_to_second_endpoint():
    seen = []
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass
        def do_POST(self):
            seen.append(self.path)
            self.send_response(302)
            self.send_header("Location", "/unexpected/")
            self.end_headers()
        def do_GET(self):
            seen.append(self.path)
            self.send_response(200)
            self.end_headers()
    server = HTTPServer(("127.0.0.1",0),Handler)
    worker = Thread(target=server.serve_forever,daemon=True)
    worker.start()
    try:
        transport = DjangoTransport(f"http://127.0.0.1:{server.server_port}",allow_http_local=True)
        with pytest.raises(ConnectionError):
            transport.send_reading({"id":"demo"},"fake-token")
        assert seen == ["/api/ingest/"]
    finally:
        server.shutdown()
        worker.join()
        server.server_close()


@pytest.mark.parametrize("url", [
    "https://user:secret@example.invalid",
    "https://example.invalid/path",
    "https://example.invalid/?q=1",
    "https://example.invalid/#fragment",
    "http://example.invalid",
])
def test_invalid_origin_rejected(url):
    with pytest.raises(ValueError):
        validate_base_url(url,allow_http_local=True)


def test_replacement_sensor_must_recover_after_detection():
    start = datetime(2026, 11, 17, tzinfo=timezone.utc)
    old = [(start+timedelta(minutes=i*5), -14) for i in range(5)]
    detected = start+timedelta(minutes=20)
    recovered = detected+timedelta(minutes=5)
    assert route_episodes({"old":old,"new":[(detected,-20)]}, required_streams={"new"})[0][1] is None
    assert route_episodes({"old":old,"new":[(recovered,-20)]}, required_streams={"new"})[0][1] == recovered
