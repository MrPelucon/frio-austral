from io import BytesIO

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from friotrack.certificate_signing import (
    generate_private_key_file,
    load_private_key,
    manifest_sha256,
    sign_manifest,
    verify_manifest,
)
from friotrack.certificate import render_certificate


def _records():
    return [
        {"id": "b", "timestamp_utc": "2026-12-01T10:05:00+00:00", "temperature_c": -20},
        {"id": "a", "timestamp_utc": "2026-12-01T10:00:00+00:00", "temperature_c": -21},
    ]


def test_ed25519_certificate_manifest_verifies_and_detects_changes():
    records = _records()
    key = Ed25519PrivateKey.generate()
    proof = sign_manifest(records, "RUTA-1", key)

    assert proof["sha256"] == manifest_sha256(records, "RUTA-1")
    assert verify_manifest(records, "RUTA-1", proof["signature"], proof["public_key"])
    changed = [dict(record) for record in records]
    changed[0]["temperature_c"] = -19
    assert not verify_manifest(changed, "RUTA-1", proof["signature"], proof["public_key"])
    assert not verify_manifest(records, "RUTA-2", proof["signature"], proof["public_key"])


def test_manifest_is_order_independent_and_rejects_nonfinite_temperatures():
    records = _records()
    assert manifest_sha256(records, "RUTA-1") == manifest_sha256(list(reversed(records)), "RUTA-1")
    records[0]["temperature_c"] = float("nan")
    try:
        manifest_sha256(records, "RUTA-1")
    except ValueError:
        pass
    else:
        raise AssertionError("El manifiesto no debe aceptar temperaturas no finitas.")


def test_certificate_pdf_contains_verifiable_signature_metadata():
    stream = BytesIO()
    key = Ed25519PrivateKey.generate()
    records = _records()
    digest = render_certificate(stream, records, "RUTA-1", signing_key=key)
    assert len(digest) == 64
    assert stream.getvalue().startswith(b"%PDF-")
    assert b"ED25519-PUBLIC" in stream.getvalue()
    assert b"ED25519-SIGNATURE" in stream.getvalue()


def test_signing_key_generation_is_exclusive_and_loadable(tmp_path):
    key_path = tmp_path / "private.pem"
    fingerprint = generate_private_key_file(key_path)
    loaded = load_private_key(key_path)
    proof = sign_manifest(_records(), "RUTA-1", loaded)
    assert proof["fingerprint"] == fingerprint
    with pytest.raises(FileExistsError):
        generate_private_key_file(key_path)


def test_full_pdf_signature_rejects_changes_and_trailing_data(tmp_path):
    from friotrack.pdf_signature import verify_pdf_bytes

    path = tmp_path / "ruta.pdf"
    key = Ed25519PrivateKey.generate()
    fingerprint = sign_manifest(_records(), "RUTA-1", key)["fingerprint"]
    render_certificate(path, _records(), "RUTA-1", signing_key=key)
    document = path.read_bytes()
    verify_pdf_bytes(document, fingerprint)
    # Cambio de título, con los mismos datos térmicos y un PDF aún legible.
    from pypdf import PdfReader, PdfWriter
    output = BytesIO()
    updated = PdfWriter(BytesIO(document), incremental=True)
    updated.add_metadata({"/Title": "Certificado demostrativo de ruta RUTA-2"})
    updated.write(output)
    changed = output.getvalue()
    assert PdfReader(BytesIO(changed)).metadata.title.endswith("RUTA-2")
    assert PdfReader(BytesIO(changed)).metadata.subject == PdfReader(BytesIO(document)).metadata.subject
    assert b"ReportLab" in document
    modified_byte = document.replace(b"ReportLab", b"reportLab", 1)
    for altered in (changed, modified_byte, document + b" "):
        with pytest.raises(ValueError):
            verify_pdf_bytes(altered, fingerprint)
    with pytest.raises(ValueError, match="huella"):
        verify_pdf_bytes(document, "0" * 64)
