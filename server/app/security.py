import hashlib
import secrets

def hash_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode()).hexdigest()

def generate_api_key() -> tuple[str, str, str]:
    """Return (raw_key, display_prefix, sha256_hash). The raw key is never stored."""
    
    raw = "pg_live_" + secrets.token_urlsafe(32)
    return raw, raw[:12], hash_key(raw)