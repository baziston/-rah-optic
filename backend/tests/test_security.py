"""Unit tests for password hashing and token helpers (no database needed)."""

import pytest

from backend.app.core.security import (
    generate_token,
    hash_password,
    hash_token,
    verify_password,
)

PASSWORD = "Secret12345"


def test_hash_and_verify_roundtrip():
    stored = hash_password(PASSWORD)

    assert stored.startswith("scrypt$")
    assert verify_password(PASSWORD, stored) is True


def test_wrong_password_is_rejected():
    stored = hash_password(PASSWORD)

    assert verify_password("Secret12346", stored) is False


def test_plaintext_is_never_stored():
    stored = hash_password(PASSWORD)

    assert PASSWORD not in stored


def test_same_password_produces_different_hashes():
    assert hash_password(PASSWORD) != hash_password(PASSWORD)


@pytest.mark.parametrize(
    "stored",
    [
        "",
        "not-a-hash",
        "bcrypt$1$2$3$4$5",
        "scrypt$0$8$1$YWJj$ZGVm",
        "scrypt$16384$8$1$***$***",
        "scrypt$16384$8$1$YWJj",
    ],
)
def test_malformed_hash_is_rejected(stored):
    assert verify_password(PASSWORD, stored) is False


def test_tampered_hash_is_rejected():
    stored = hash_password(PASSWORD)
    parts = stored.split("$")
    parts[-1] = "A" * len(parts[-1])

    assert verify_password(PASSWORD, "$".join(parts)) is False


def test_empty_password_is_rejected():
    assert verify_password("", hash_password(PASSWORD)) is False


def test_token_hash_is_deterministic_and_unique():
    token = generate_token()

    assert len(token) >= 32
    assert hash_token(token) == hash_token(token)
    assert hash_token(token) != hash_token(generate_token())
    assert token not in hash_token(token)
