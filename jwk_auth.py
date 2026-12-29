"""
DocuSense AI — JWK / JWT Authentication Module (RS256)

- Generates and caches an RSA-2048 private key in `jwk_private.pem` (git-ignored)
  or loads it from the `JWK_PRIVATE_KEY_PEM` environment variable.
- Publishes ONLY the public key as a standard RFC 7517 JWK Set (`get_public_jwks`).
- Issues and verifies short-lived RS256 JWT access tokens (`issue_token` / `verify_token`).
"""

import base64
import hashlib
import json
import os
import time
from pathlib import Path

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

BASE_DIR = Path(__file__).resolve().parent
PRIVATE_KEY_FILE = BASE_DIR / "jwk_private.pem"
JWT_ALGORITHM = "RS256"
JWT_ISSUER = "docusense-ai"
DEFAULT_TOKEN_TTL_SECONDS = int(os.getenv("JWT_TTL_SECONDS", "3600"))


def _b64url_uint(value: int) -> str:
    raw = value.to_bytes((value.bit_length() + 7) // 8, byteorder="big")
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _load_or_create_private_key():
    env_pem = os.getenv("JWK_PRIVATE_KEY_PEM", "").strip()
    if env_pem:
        pem_bytes = env_pem.replace("\\n", "\n").encode("utf-8")
        return serialization.load_pem_private_key(pem_bytes, password=None)

    if PRIVATE_KEY_FILE.exists():
        return serialization.load_pem_private_key(
            PRIVATE_KEY_FILE.read_bytes(), password=None
        )

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem_bytes = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    PRIVATE_KEY_FILE.write_bytes(pem_bytes)
    try:
        os.chmod(PRIVATE_KEY_FILE, 0o600)
    except OSError:
        pass
    return private_key


_PRIVATE_KEY = _load_or_create_private_key()
_PUBLIC_KEY = _PRIVATE_KEY.public_key()
_PUBLIC_NUMBERS = _PUBLIC_KEY.public_numbers()

_MODULUS_B64 = _b64url_uint(_PUBLIC_NUMBERS.n)
_EXPONENT_B64 = _b64url_uint(_PUBLIC_NUMBERS.e)

# RFC 7638-style thumbprint for key ID (`kid`)
_THUMBPRINT_JSON = json.dumps(
    {"e": _EXPONENT_B64, "kty": "RSA", "n": _MODULUS_B64},
    separators=(",", ":"),
    sort_keys=True,
).encode("utf-8")
KEY_ID = base64.urlsafe_b64encode(hashlib.sha256(_THUMBPRINT_JSON).digest()).rstrip(b"=").decode("ascii")


def get_public_jwks() -> dict:
    """Return an RFC 7517 JWK Set containing ONLY the public RSA key."""
    return {
        "keys": [
            {
                "kty": "RSA",
                "use": "sig",
                "alg": JWT_ALGORITHM,
                "kid": KEY_ID,
                "n": _MODULUS_B64,
                "e": _EXPONENT_B64,
            }
        ]
    }


def issue_token(user_id: int, username: str, name: str, ttl_seconds: int = DEFAULT_TOKEN_TTL_SECONDS) -> dict:
    """Sign and return a short-lived RS256 JWT access token."""
    now = int(time.time())
    payload = {
        "iss": JWT_ISSUER,
        "sub": str(user_id),
        "username": username,
        "name": name,
        "iat": now,
        "exp": now + ttl_seconds,
    }
    token = jwt.encode(
        payload,
        _PRIVATE_KEY,
        algorithm=JWT_ALGORITHM,
        headers={"kid": KEY_ID, "typ": "JWT"},
    )
    return {
        "access_token": token,
        "token_type": "Bearer",
        "expires_in": ttl_seconds,
        "alg": JWT_ALGORITHM,
        "kid": KEY_ID,
    }


def verify_token(token: str) -> dict:
    """Verify an RS256 JWT signature, issuer, and expiry; return decoded claims."""
    return jwt.decode(
        token,
        _PUBLIC_KEY,
        algorithms=[JWT_ALGORITHM],
        issuer=JWT_ISSUER,
        options={"require": ["sub", "iss", "exp", "iat"]},
    )
