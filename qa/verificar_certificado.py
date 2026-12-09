"""Verifica el documento PDF y, opcionalmente, su manifiesto y la copia exacta de entrega."""
import argparse
import base64
import hashlib
import json
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from pypdf import PdfReader
from io import BytesIO
from friotrack.pdf_signature import verify_pdf_bytes

from friotrack.certificate_signing import manifest_sha256, verify_manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("datos", type=Path, nargs="?", help="JSON con manifiesto, readings y route_id")
    parser.add_argument("--huella", required=True, help="SHA-256 de la clave pública de confianza")
    parser.add_argument("--firma-exacta", type=Path, help="Firma Ed25519 separada de la copia de entrega")
    args = parser.parse_args()
    document = args.pdf.read_bytes()
    try:
        public_key = verify_pdf_bytes(document, args.huella)
        if args.firma_exacta:
            public_key.verify(args.firma_exacta.read_bytes(), document)
    except InvalidSignature:
        raise SystemExit("Los bytes del archivo difieren de la copia firmada para la entrega.")
    except Exception as exc:
        raise SystemExit("Verificación del PDF fallida: " + str(exc)) from exc
    print("Firma de documento válida. Cobertura íntegra del PDF.")
    if args.firma_exacta:
        print("Firma de la copia exacta verificada, incluida la firma embebida.")
    if args.datos is None:
        return
    manifest = json.loads(args.datos.read_text(encoding="utf-8"))["manifiesto"]
    fields = dict(pair.split("=", 1) for pair in PdfReader(BytesIO(document)).metadata.subject.split("; "))
    public_key = fields.get("ED25519-PUBLIC")
    if not public_key:
        raise SystemExit("El documento carece de firma Ed25519.")
    fingerprint = hashlib.sha256(base64.urlsafe_b64decode(public_key)).hexdigest()
    if fingerprint != args.huella.strip().lower():
        raise SystemExit("La huella de la clave no coincide con la del emisor.")
    readings, route = manifest["readings"], manifest["route_id"]
    if fields["SHA-256"] != manifest_sha256(readings, route) or not verify_manifest(
        readings, route, fields["ED25519-SIGNATURE"], public_key
    ):
        raise SystemExit("El manifiesto no supera la verificación.")
    print(f"Firma Ed25519 válida. Ruta {route}, {len(readings)} lecturas.")


if __name__ == "__main__":
    main()
