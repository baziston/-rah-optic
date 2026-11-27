"""Password hashing and opaque session-token helpers.

Passwords are hashed with the standard library's scrypt implementation
(`hashlib.scrypt`), so no third-party crypto dependency is required and no
secret key has to be managed.

Stored format::

    scrypt$<n>$<r>$<p>$<base64 salt>$<base64 derived key>

Access tokens are 256-bit random strings handed to the client. Only their
SHA-256 digest is stored in the database, so a leaked database dump cannot be
replayed as a live session.
"""

import base64
import hashlib
import hmac
import secrets

_ALGORITHM = "scrypt"

_SCRYPT_N = 2**14
_SCRYPT_R = 8
_SCRYPT_P = 1
_SCRYPT_MAXMEM = 64 * 1024 * 1024

# Bound the parameters we accept back from storage so a tampered hash row
# cannot force an enormous amount of work on the server.
_SCRYPT_MAX_N = 2**18
_SCRYPT_MAX_R = 16
_SCRYPT_MAX_P = 4

_SALT_BYTES = 16
_KEY_BYTES = 32

TOKEN_BYTES = 32


def _b64encode(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")


def _b64decode(value: str) -> bytes:
    return base64.b64decode(value.encode("ascii"), validate=True)


def _derive(
    password: str,
    salt: bytes,
    n: int,
    r: int,
    p: int,
) -> bytes:
    return hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=n,
        r=r,
        p=p,
        maxmem=_SCRYPT_MAXMEM,
        dklen=_KEY_BYTES,
    )


def hash_password(password: str) -> str:
    """Hash a plaintext password into the storable `scrypt$...` format."""
    if not password:
        raise ValueError("password must not be empty")

    salt = secrets.token_bytes(_SALT_BYTES)
    derived = _derive(password, salt, _SCRYPT_N, _SCRYPT_R, _SCRYPT_P)

    return "$".join(
        [
            _ALGORITHM,
            str(_SCRYPT_N),
            str(_SCRYPT_R),
            str(_SCRYPT_P),
            _b64encode(salt),
            _b64encode(derived),
        ]
    )


def verify_password(password: str, stored: str) -> bool:
    """Check a plaintext password against a stored hash.

    Returns False (never raises) for malformed or unsupported hashes.
    """
    if not password or not stored:
        return False

    parts = stored.split("$")

    if len(parts) != 6:
        return False

    algorithm, n, r, p, salt_b64, hash_b64 = parts

    if algorithm != _ALGORITHM:
        return False

    try:
        n_value = int(n)
        r_value = int(r)
        p_value = int(p)
        salt = _b64decode(salt_b64)
        expected = _b64decode(hash_b64)
    except (ValueError, TypeError):
        return False

    if not (
        2 <= n_value <= _SCRYPT_MAX_N
        and 1 <= r_value <= _SCRYPT_MAX_R
        and 1 <= p_value <= _SCRYPT_MAX_P
        and n_value & (n_value - 1) == 0
    ):
        return False

    try:
        derived = _derive(password, salt, n_value, r_value, p_value)
    except (ValueError, MemoryError):
        return False

    return hmac.compare_digest(derived, expected)


def generate_token() -> str:
    """Create a new opaque access token (returned to the client once)."""
    return secrets.token_urlsafe(TOKEN_BYTES)


def hash_token(token: str) -> str:
    """Digest an access token for storage and lookup."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
