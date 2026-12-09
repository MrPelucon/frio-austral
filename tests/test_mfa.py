import pytest

from backend.accounts.mfa import (
    decrypt_totp_secret,
    encrypt_totp_secret,
    matching_totp_counter,
    new_totp_secret,
    totp_code,
)


def test_totp_matches_rfc_6238_sha1_vector():
    secret = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"
    assert totp_code(secret, at=59) == "287082"
    assert totp_code(secret, at=1111111109) == "081804"


def test_totp_enrollment_secret_encrypts_and_only_accepts_current_window():
    secret = new_totp_secret()
    key = "test-only-mfa-encryption-key"
    encrypted = encrypt_totp_secret(secret, key)
    assert encrypted != secret
    assert decrypt_totp_secret(encrypted, key) == secret

    at = 1_800_000_000
    code = totp_code(secret, at=at)
    assert matching_totp_counter(secret, code, at=at) == at // 30
    assert matching_totp_counter(secret, "abc123", at=at) is None
    with pytest.raises(ValueError):
        decrypt_totp_secret(encrypted, "different-key")
