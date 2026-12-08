"""Política común de transporte: no seguir redirecciones con credenciales."""
import json
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, HTTPSHandler, build_opener


class RejectRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ConnectionError("Redirección HTTP rechazada; verifique el endpoint configurado.")


def validate_base_url(url, allow_http_local=False):
    if not isinstance(url, str) or any(ch.isspace() for ch in url):
        raise ValueError("URL de API inválida")
    parsed = urlsplit(url)
    if (not parsed.hostname or parsed.username is not None or parsed.password is not None
            or parsed.query or parsed.fragment or parsed.path not in ("", "/")):
        raise ValueError("Use únicamente el origen de la API, sin credenciales ni parámetros.")
    # Valida también el puerto, que urlsplit comprueba al consultarlo.
    if parsed.port is not None and not 1 <= parsed.port <= 65535:
        raise ValueError("Puerto inválido")
    if parsed.scheme == "https":
        return url.rstrip("/")
    if allow_http_local and parsed.scheme == "http" and parsed.hostname in ("127.0.0.1", "localhost"):
        return url.rstrip("/")
    raise ValueError("HTTPS/TLS 1.3 obligatorio salvo demo HTTP local explícita")


def secure_opener(context):
    return build_opener(RejectRedirects(), HTTPSHandler(context=context))


def confirmed_ack(raw, expected_id):
    try:
        answer = json.loads(raw) if isinstance(raw, (bytes, str)) else raw
        if not isinstance(answer, dict) or str(answer.get("ack")) != str(expected_id):
            raise ValueError("ACK no corresponde")
        return answer
    except (ValueError, TypeError, UnicodeError) as exc:
        raise ConnectionError("Servidor no confirmó el identificador original") from exc
