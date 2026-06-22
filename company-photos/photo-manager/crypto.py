"""Per-photo encrypted reference ("token").

We encrypt ONLY the photo's UUID (never its storage path), so that:
  * tokens are opaque - they reveal nothing and cannot be guessed or
    enumerated to reach other photos, and
  * the storage layout can be moved or re-keyed later without breaking
    any token that was already handed out.

Token format:  base64url( nonce[12] + AES-GCM(ciphertext + tag) )
"""
import base64
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from config import SECRET_KEY


def _key() -> bytes:
    if not SECRET_KEY or len(SECRET_KEY) != 64:
        raise SystemExit(
            "SECRET_KEY must be 64 hex chars (32 bytes).\n"
            'Generate one with: python -c "import secrets;print(secrets.token_hex(32))"'
        )
    return bytes.fromhex(SECRET_KEY)


def make_token(photo_id: str) -> str:
    """Encrypt a photo id into an opaque, URL-safe token."""
    aes = AESGCM(_key())
    nonce = os.urandom(12)
    ciphertext = aes.encrypt(nonce, photo_id.encode("utf-8"), None)
    return base64.urlsafe_b64encode(nonce + ciphertext).decode("ascii").rstrip("=")


def resolve_token(token: str) -> str:
    """Decrypt a token back into the photo id. Raises if it was tampered with."""
    padded = token + "=" * (-len(token) % 4)
    raw = base64.urlsafe_b64decode(padded)
    nonce, ciphertext = raw[:12], raw[12:]
    aes = AESGCM(_key())
    return aes.decrypt(nonce, ciphertext, None).decode("utf-8")
