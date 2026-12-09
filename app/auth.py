
import hashlib

from fastapi import HTTPException

from app.config import API_KEYS


def hash_api_key(api_key: str) -> str:
    """Return the SHA-256 hash of an API key."""
    return hashlib.sha256(api_key.encode()).hexdigest()


def authenticate(authorization: str | None) -> str:
    """Validate a Bearer token and return the associated team."""

    if not authorization:
        raise HTTPException(
            status_code=401,
            detail="Unauthorized",
        )

    parts = authorization.split()

    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="Unauthorized",
        )

    api_key = parts[1]
    key_hash = hash_api_key(api_key)

    account = API_KEYS.get(key_hash)

    if not account or account["revoked"]:
        raise HTTPException(
            status_code=401,
            detail="Unauthorized",
        )

    return account["team"]