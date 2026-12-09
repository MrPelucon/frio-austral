"""Cliente remoto real para el prototipo Django; datos cifrados se mantienen cifrados."""
import json
from urllib.parse import urlsplit
from urllib.request import Request
from urllib.error import HTTPError, URLError
from .security import strict_tls_context
from .transport_security import validate_base_url, secure_opener, confirmed_ack


class DjangoTransport:
    def __init__(self, base_url, allow_http_local=False, timeout=5):
        self.base = validate_base_url(base_url, allow_http_local)
        self.context = strict_tls_context() if urlsplit(self.base).scheme == "https" else None
        self.opener = secure_opener(self.context)
        self.timeout = timeout

    def _call(self, endpoint, token=None, obj=None):
        headers = {"Accept": "application/json"}
        if token: headers["Authorization"] = "Bearer " + token
        body = None
        if obj is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        req = Request(self.base + endpoint, data=body, headers=headers, method="POST" if body is not None else "GET")
        with self.opener.open(req, timeout=self.timeout) as response:
            if not (200 <= response.status < 300):
                raise ConnectionError("Servidor rechazó el lote")
            return response.read()

    def ping(self):
        try:
            self._call("/api/v1/health/")
            return True
        except (OSError, ValueError, HTTPError, URLError):
            return False

    def _confirmed(self, endpoint, record, token):
        raw = self._call(endpoint, token, dict(record))
        return confirmed_ack(raw, record['id'])

    def send_reading(self, record, token):
        return self._confirmed("/api/ingest/", record, token)

    def send_alert(self, record, token):
        return self._confirmed("/api/alerts/", record, token)
