"""Módulo A: sincronización offline-first, alertas priorizadas y HTTPS/TLS 1.3."""
import json
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from .security import require_https, strict_tls_context
import time


class TransportOffline(ConnectionError):
    pass


class SimulatedTransport:
    """Adaptador para pruebas sin red, sin servicios de pago ni correo reales."""
    def __init__(self, cloud_service, online=False):
        self.cloud = cloud_service
        self.online = online

    def ping(self):
        return self.online

    def send_reading(self, record, token):
        if not self.online: raise TransportOffline("Sin 3G/4G/5G")
        self.cloud.ingest_reading(record, token)

    def send_alert(self, alert, token):
        if not self.online: raise TransportOffline("Sin 3G/4G/5G")
        self.cloud.ingest_alert(alert, token)


class SecureHttpTransport:
    """Cliente de referencia de API; endpoint externo debe exponer /health, /readings, /alerts."""
    def __init__(self, base_url, timeout=5):
        self.url = require_https(base_url).rstrip("/")
        self.ssl_context = strict_tls_context()
        self.timeout = timeout

    def _request(self, endpoint, token=None, data=None):
        headers = {"Accept": "application/json"}
        if token: headers["Authorization"] = "Bearer " + token
        if data is not None: headers["Content-Type"] = "application/json"
        body = json.dumps(data).encode() if data is not None else None
        req = Request(self.url + endpoint, data=body, headers=headers,
                      method="POST" if body is not None else "GET")
        with urlopen(req, context=self.ssl_context, timeout=self.timeout) as response:
            if not 200 <= response.status < 300:
                raise ConnectionError("Servidor no confirmó el registro")
            return response.read()

    def ping(self):
        try:
            self._request("/health")
            return True
        except (OSError, ValueError):
            return False

    def send_reading(self, record, token):
        self._request("/readings", token, dict(record))

    def send_alert(self, alert, token):
        self._request("/alerts", token, dict(alert))


class SyncManager:
    def __init__(self, local, transport, token):
        self.local, self.transport, self.token = local, transport, token

    def sync_once(self):
        stats = {"alerts": 0, "readings": 0, "pending": 0}
        if not self.transport.ping():
            stats["pending"] = len(self.local.pending_readings()) + len(self.local.pending_alerts())
            return stats
        # Prioridad RN-02: eventos críticos antes de series históricas.
        for table, items, sender, key in (
            ("local_alerts", self.local.pending_alerts(), self.transport.send_alert, "alerts"),
            ("readings", self.local.pending_readings(), self.transport.send_reading, "readings"),
        ):
            for record in items:
                try:
                    sender(dict(record), self.token)
                    self.local.mark(table, record["id"]) # ack antes de marcar
                    stats[key] += 1
                except HTTPError: # 4xx/5xx requieren gestión diferenciada, no ACK
                    raise
                except (TransportOffline, TimeoutError, ConnectionError, URLError):
                    stats["pending"] = len(self.local.pending_readings()) + len(self.local.pending_alerts())
                    return stats
        stats["pending"] = len(self.local.pending_readings()) + len(self.local.pending_alerts())
        return stats


def watch_and_sync(manager, interval_sec=5, *, max_cycles=None, sleep_fn=None, on_result=None):
    """Monitorea recuperación de red y reenvía pendientes hasta ACK.

    Es un proceso CLI (no servicio en segundo plano del sistema operativo).
    Por defecto continúa hasta Ctrl+C; max_cycles permite pruebas deterministas.
    """
    if not 2 <= interval_sec <= 3600:
        raise ValueError("Intervalo debe estar entre 2 y 3600 segundos")
    sleep_fn = sleep_fn or time.sleep
    on_result = on_result or (lambda message: print(message, flush=True))
    cycles = 0
    while max_cycles is None or cycles < max_cycles:
        try:
            result = manager.sync_once()
            on_result(f"Sincronización: {result}")
        except HTTPError as err:
            # Nunca se marcan registros como sincronizados ante HTTP 4xx/5xx.
            on_result(f"Servidor rechazó solicitud (HTTP {err.code}); pendientes conservados")
        except (ConnectionError, TimeoutError, URLError, OSError) as err:
            on_result(f"Sin red o servidor inaccesible; pendientes conservados: {type(err).__name__}")
        cycles += 1
        if max_cycles is None or cycles < max_cycles:
            sleep_fn(interval_sec)
    return cycles
