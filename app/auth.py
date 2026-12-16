"""Auth scaffolding using standard-library JWT (HS256) primitives.

No third-party JWT library — HMAC-SHA256 + base64url only.
Full ticket APIs arrive in Milestone 2; this module supports login scaffolding.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from dataclasses import dataclass
from typing import Any, Optional

from app.config import get_settings
from app.models.enums import UserRole

# PBKDF2 parameters for synthetic seed passwords only.
_PBKDF2_ITERATIONS = 120_000
_SALT_BYTES = 16


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(value + padding)


def hash_password(password: str, *, salt: Optional[bytes] = None) -> str:
    """Return `salt_hex$pbkdf2_sha256_hex` for storage."""
    if salt is None:
        salt = secrets.token_bytes(_SALT_BYTES)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        _PBKDF2_ITERATIONS,
    )
    return f"{salt.hex()}${digest.hex()}"


def verify_password(password: str, password_hash: str) -> bool:
    try:
        salt_hex, digest_hex = password_hash.split("$", 1)
        salt = bytes.fromhex(salt_hex)
    except (ValueError, TypeError):
        return False
    candidate = hash_password(password, salt=salt)
    return hmac.compare_digest(candidate, password_hash)


@dataclass(frozen=True)
class TokenClaims:
    sub: str
    role: UserRole
    exp: int
    iss: str


def create_access_token(*, subject: str, role: UserRole | str) -> str:
    settings = get_settings()
    now = int(time.time())
    role_value = role.value if isinstance(role, UserRole) else UserRole(role).value
    header = {"alg": "HS256", "typ": "JWT"}
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role_value,
        "iss": settings.jwt_issuer,
        "iat": now,
        "exp": now + settings.jwt_ttl_seconds,
    }
    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    signature = hmac.new(
        settings.jwt_secret.encode("utf-8"),
        signing_input,
        hashlib.sha256,
    ).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(signature)}"


def decode_access_token(token: str) -> TokenClaims:
    settings = get_settings()
    try:
        header_b64, payload_b64, signature_b64 = token.split(".")
    except ValueError as exc:
        raise ValueError("Malformed token") from exc

    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    expected = hmac.new(
        settings.jwt_secret.encode("utf-8"),
        signing_input,
        hashlib.sha256,
    ).digest()
    if not hmac.compare_digest(expected, _b64url_decode(signature_b64)):
        raise ValueError("Invalid token signature")

    payload = json.loads(_b64url_decode(payload_b64))
    if payload.get("iss") != settings.jwt_issuer:
        raise ValueError("Invalid token issuer")
    if int(payload["exp"]) < int(time.time()):
        raise ValueError("Token expired")

    return TokenClaims(
        sub=str(payload["sub"]),
        role=UserRole(payload["role"]),
        exp=int(payload["exp"]),
        iss=str(payload["iss"]),
    )
