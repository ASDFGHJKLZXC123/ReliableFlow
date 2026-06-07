import hashlib
import secrets


_PREFIX = "rfk_"
_TOKEN_BYTES = 32


def generate_api_key() -> tuple[str, str]:
    """Return (raw_key, key_hash). raw_key is shown to the user once."""
    token = secrets.token_hex(_TOKEN_BYTES)
    raw_key = f"{_PREFIX}{token}"
    return raw_key, hash_api_key(raw_key)


def hash_api_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode()).hexdigest()


def key_prefix(raw_key: str) -> str:
    return raw_key[:12]


def verify_api_key(raw_key: str, stored_hash: str) -> bool:
    return secrets.compare_digest(hash_api_key(raw_key), stored_hash)
