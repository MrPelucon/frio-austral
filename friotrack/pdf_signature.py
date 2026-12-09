"""Firma PDF embebida y verificación local contra la huella de la clave del emisor."""
import hashlib
from datetime import datetime, timedelta, timezone
from io import BytesIO

from asn1crypto import keys as asn1_keys, x509 as asn1_x509
from cryptography import x509
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.x509.oid import NameOID
from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
from pyhanko.pdf_utils.reader import PdfFileReader
from pyhanko.sign import fields, signers
from pyhanko.sign.validation import validate_pdf_signature
from pyhanko.sign.validation.status import SignatureCoverageLevel
from pyhanko_certvalidator import ValidationContext
from pyhanko_certvalidator.registry import SimpleCertificateStore


def sign_pdf_bytes(document, key):
    # El certificado de proyecto identifica la clave local mediante su huella pública.
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Frio-Austral Track - prototipo")])
    now = datetime.now(timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(minutes=5)).not_valid_after(now + timedelta(days=730))
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .add_extension(x509.KeyUsage(digital_signature=True, content_commitment=True,
                                         key_encipherment=False, data_encipherment=False,
                                         key_agreement=False, key_cert_sign=False, crl_sign=False,
                                         encipher_only=False, decipher_only=False), critical=True)
            .sign(key, algorithm=None))
    signer = signers.SimpleSigner(
        signing_cert=asn1_x509.Certificate.load(cert.public_bytes(serialization.Encoding.DER)),
        signing_key=asn1_keys.PrivateKeyInfo.load(key.private_bytes(
            serialization.Encoding.DER, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())),
        cert_registry=SimpleCertificateStore(),
    )
    output = BytesIO()
    signers.sign_pdf(
        IncrementalPdfFileWriter(BytesIO(document)),
        signers.PdfSignatureMetadata(field_name="FirmaFrioAustral", md_algorithm="sha512",
                                     subfilter=fields.SigSeedSubFilter.PADES),
        signer=signer, output=output,
    )
    return output.getvalue()


def verify_pdf_bytes(document, trusted_fingerprint):
    """Exige Ed25519, la clave esperada e integridad de la última revisión completa."""
    embedded = PdfFileReader(BytesIO(document)).embedded_regular_signatures
    if len(embedded) != 1:
        raise ValueError("Se esperaba una firma de documento.")
    signature = embedded[0]
    cert = signature.signer_cert
    public = x509.load_der_x509_certificate(cert.dump()).public_key()
    if not isinstance(public, Ed25519PublicKey):
        raise ValueError("El firmante no utiliza Ed25519.")
    raw = public.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    if hashlib.sha256(raw).hexdigest() != trusted_fingerprint.strip().lower():
        raise ValueError("La clave del firmante difiere de la huella de confianza.")
    context = ValidationContext(trust_roots=[cert], allow_fetching=False)
    status = validate_pdf_signature(signature, signer_validation_context=context)
    ranges = signature.byte_range
    if (not status.bottom_line or status.coverage != SignatureCoverageLevel.ENTIRE_FILE
            or ranges[-2] + ranges[-1] != len(document)):
        raise ValueError("La firma no valida la versión completa de este PDF.")
    return public
