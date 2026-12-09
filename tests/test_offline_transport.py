import pytest
from friotrack.http_bridge import DjangoTransport

def test_http_remote_forbidden():
    with pytest.raises(ValueError):
        DjangoTransport('http://example.com', allow_http_local=True)

def test_http_local_requires_explicit_flag():
    with pytest.raises(ValueError):
        DjangoTransport('http://127.0.0.1:8000')

def test_local_flag_only_on_loopback():
    transport = DjangoTransport('http://localhost:8000', allow_http_local=True)
    assert transport.context is None


def test_watch_recovers_network_automatically(tmp_path):
    """Vigilar detecta caída/recuperación, envía pendientes solo tras ACK."""
    import os
    from datetime import datetime, timezone
    from friotrack.security import CryptoBox, TokenSigner
    from friotrack.storage import CloudStore, LocalStore
    from friotrack.server import IngestService
    from friotrack.sync import SimulatedTransport, SyncManager, watch_and_sync
    crypto = CryptoBox(os.urandom(32))
    local = LocalStore(str(tmp_path / 'local.sqlite'), crypto)
    cloud = CloudStore(':memory:')
    signer = TokenSigner(os.urandom(32))
    backend = IngestService(cloud, signer)
    transport = SimulatedTransport(backend, online=False)
    token = signer.mint('hernan', 'conductor', ['RUTA-12'])
    local.add_reading('RUTA-12', 'hernan', 'CAM-12',
                      datetime.now(timezone.utc), -19.8, -42.5, -73.7)
    messages = []
    def recover(_seconds):
        transport.online = True
    cycles = watch_and_sync(SyncManager(local, transport, token), 2,
                            max_cycles=2, sleep_fn=recover, on_result=messages.append)
    assert cycles == 2
    assert len(local.pending_readings()) == 0
    assert cloud.count('received_readings') == 1
    assert "'pending': 1" in messages[0]
    assert "'pending': 0" in messages[1]


def test_watch_rejects_invalid_interval():
    from friotrack.sync import watch_and_sync
    import pytest
    with pytest.raises(ValueError):
        watch_and_sync(None, 0, max_cycles=1)


def test_django_transport_requires_matching_ack(monkeypatch):
    transport = DjangoTransport("http://localhost:8000", allow_http_local=True)
    monkeypatch.setattr(transport, "_call", lambda *args: b'{"ack":"other"}')
    with pytest.raises(ConnectionError):
        transport.send_reading({"id": "expected"}, "token")
    monkeypatch.setattr(transport, "_call", lambda *args: b'{"ack":"expected"}')
    assert transport.send_reading({"id": "expected"}, "token")["ack"] == "expected"
