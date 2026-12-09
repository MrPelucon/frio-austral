"""Comprueba /api/v1/health/ de Django por TLS 1.3 en loopback.

Desde la raíz configurada: python -m qa.verificar_tls_local
El certificado y su clave solo existen en un directorio temporal.
"""
import ipaddress
import os
import ssl
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from wsgiref.simple_server import make_server

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from django.core.wsgi import get_wsgi_application
from django.test import override_settings

from friotrack.http_bridge import DjangoTransport


def create_server_context(directory):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    owner = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")])
    now = datetime.now(timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(owner).issuer_name(owner).public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=1))
        .not_valid_after(now + timedelta(hours=1))
        .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]), critical=False)
        .sign(key, hashes.SHA256())
    )
    cert_file, key_file = directory / "laboratorio.crt", directory / "laboratorio.key"
    cert_file.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    key_file.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                           serialization.NoEncryption()))
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = context.maximum_version = ssl.TLSVersion.TLSv1_3
    context.load_cert_chain(cert_file, key_file)
    return context, cert_file


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
    application = get_wsgi_application()

    def health(environ, start_response):
        if environ["REQUEST_METHOD"] == "GET" and environ["PATH_INFO"] == "/api/v1/health/":
            return application(environ, start_response)
        start_response("404 Not Found", [("Content-Length", "0")])
        return [b""]

    with TemporaryDirectory() as directory, override_settings(ALLOWED_HOSTS=["127.0.0.1"]):
        context, cert_file = create_server_context(Path(directory))
        with make_server("127.0.0.1", 0, health) as server:
            server.base_environ["HTTPS"] = "on"
            server.socket = context.wrap_socket(server.socket, server_side=True)
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                client = DjangoTransport(f"https://127.0.0.1:{server.server_port}")
                client.context.load_verify_locations(cafile=str(cert_file))
                if not client.ping():
                    raise SystemExit("Falló la prueba de salud. Revise la conexión MySQL y la configuración local.")
                print("TLS 1.3 verificado. Django respondió al cliente con certificado e identidad validados.")
            finally:
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    main()

