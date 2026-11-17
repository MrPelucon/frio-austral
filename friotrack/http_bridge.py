"""Cliente remoto real para el prototipo Django; datos cifrados se mantienen cifrados."""
import json
import ssl
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from .security import strict_tls_context


class DjangoTransport:
    def __init__(self, base_url, allow_http_local=False, timeout=5):
        base = base_url.rstrip("/")
        parsed = urlsplit(base)
        if parsed.scheme == "https" and parsed.hostname:
            self.context = strict_tls_context()
        elif allow_http_local and parsed.scheme == "http" and parsed.hostname in ("127.0.0.1", "localhost"):
            self.context = None
        else:
            raise ValueError("HTTPS/TLS 1.3 obligatorio salvo demo explícita HTTP en localhost")
        self.base = base
        self.timeout = timeout

    def _call(self, endpoint, token=None, obj=None):
        headers = {"Accept": "application/json"}
        if token: headers["Authorization"] = "Bearer " + token
        body = None
        if obj is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        req = Request(self.base + endpoint, data=body, headers=headers, method="POST" if body is not None else "GET")
        with urlopen(req, context=self.context, timeout=self.timeout) as response:
            if not (200 <= response.status < 300):
                raise ConnectionError("Servidor rechazó el lote")
            return response.read()

    def ping(self):
        try:
            self._call("/api/health/")
            return True
        except (OSError, ValueError, HTTPError, URLError):
            return False

    def send_reading(self, record, token):
        return self._call("/api/ingest/", token, dict(record))

    def send_alert(self, record, token):
        return self._call("/api/alerts/", token, dict(record))
