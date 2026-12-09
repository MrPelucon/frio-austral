"""Ed25519 signatures for certificate manifests; this is not a legal e-signature."""
import base64
import binascii
import hashlib
import json
import os
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey


def canonical_manifest(records, route_id):
    rows = sorted(
        (
            {
                "id": str(row["id"]),
                "timestamp_utc": str(row["timestamp_utc"]),
                "temperature_c": float(row["temperature_c"]),
            }
            for row in records
        ),
        key=lambda row: (row["timestamp_utc"], row["id"]),
    )
    return json.dumps(
        {"route_id": str(route_id), "readings": rows},
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def manifest_sha256(records, route_id):
    return hashlib.sha256(canonical_manifest(records, route_id)).hexdigest()


def sign_manifest(records, route_id, private_key):
    if not isinstance(private_key, Ed25519PrivateKey):
        raise TypeError("Se requiere una clave privada Ed25519.")
    manifest = canonical_manifest(records, route_id)
    signature = private_key.sign(manifest)
    public_key = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    return {
        "sha256": hashlib.sha256(manifest).hexdigest(),
        "signature": base64.urlsafe_b64encode(signature).decode("ascii"),
        "public_key": base64.urlsafe_b64encode(public_key).decode("ascii"),
        "fingerprint": hashlib.sha256(public_key).hexdigest(),
    }


def verify_manifest(records, route_id, signature, public_key):
    try:
        signature_bytes = base64.urlsafe_b64decode(signature.encode("ascii"))
        public_key_bytes = base64.urlsafe_b64decode(public_key.encode("ascii"))
        Ed25519PublicKey.from_public_bytes(public_key_bytes).verify(
            signature_bytes,
            canonical_manifest(records, route_id),
        )
        return True
    except (InvalidSignature, ValueError, TypeError, UnicodeError, binascii.Error):
        return False


def load_private_key(filename):
    with open(filename, "rb") as key_file:
        key = serialization.load_pem_private_key(key_file.read(), password=None)
    if not isinstance(key, Ed25519PrivateKey):
        raise ValueError("La clave configurada para certificados debe ser Ed25519.")
    return key


def generate_private_key_file(filename):
    path = Path(filename)
    path.parent.mkdir(parents=True, exist_ok=True)
    key = Ed25519PrivateKey.generate()
    pem = key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(descriptor, "wb") as key_file:
            key_file.write(pem)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    public_key = key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    return hashlib.sha256(public_key).hexdigest()
