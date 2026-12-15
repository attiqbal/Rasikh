"""Second factor for staff: authenticator-app codes (TOTP, RFC 6238) and recovery codes.

Pure functions; the service stores the results. Choices, all the common defaults so any
authenticator app works (Microsoft Authenticator, Google Authenticator, 1Password, ...):
SHA-1, 6 digits, 30-second steps, one step of clock drift either way. A code is accepted at most
once (the service keeps the last accepted step). Secrets are 160 random bits, stored encrypted
with AES-256-GCM; recovery codes are 10 random characters each, stored as SHA-256 hashes.
"""

import base64
import hashlib
import hmac
import secrets
import struct
from urllib.parse import quote, urlencode

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

STEP_SECONDS = 30
DIGITS = 6
DRIFT_STEPS = 1
RECOVERY_CODE_COUNT = 10
_RECOVERY_ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"  # no 0/o, 1/l/i
ISSUER = "Rasikh"


class MfaKeyError(RuntimeError):
    """No usable encryption key: MFA enrolment is refused rather than storing a plain secret."""


def new_secret() -> bytes:
    return secrets.token_bytes(20)


def secret_b32(secret: bytes) -> str:
    return base64.b32encode(secret).decode().rstrip("=")


def otpauth_uri(secret: bytes, account: str) -> str:
    """What the enrolment QR code holds. `account` is the sign-in email (shown in the app)."""
    label = f"{quote(ISSUER)}:{quote(account)}"
    return f"otpauth://totp/{label}?" + urlencode({
        "secret": secret_b32(secret), "issuer": ISSUER, "algorithm": "SHA1",
        "digits": DIGITS, "period": STEP_SECONDS})


def step_at(unix_seconds: float) -> int:
    return int(unix_seconds // STEP_SECONDS)


def code_for(secret: bytes, step: int) -> str:
    """RFC 4226 HOTP over the time step (RFC 6238)."""
    digest = hmac.new(secret, struct.pack(">Q", step), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    number = struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF
    return str(number % 10 ** DIGITS).zfill(DIGITS)


def matching_step(secret: bytes, code: str, unix_seconds: float,
                  last_step: int | None) -> int | None:
    """The time step `code` belongs to, if it is valid now and newer than the last one used."""
    code = "".join(code.split())
    if len(code) != DIGITS or not code.isdigit():
        return None
    now_step = step_at(unix_seconds)
    for step in range(now_step - DRIFT_STEPS, now_step + DRIFT_STEPS + 1):
        if last_step is not None and step <= last_step:
            continue
        if hmac.compare_digest(code_for(secret, step), code):
            return step
    return None


def new_recovery_codes() -> list[str]:
    def one() -> str:
        raw = "".join(secrets.choice(_RECOVERY_ALPHABET) for _ in range(10))
        return f"{raw[:5]}-{raw[5:]}"
    return [one() for _ in range(RECOVERY_CODE_COUNT)]


def recovery_hash(code: str) -> str:
    clean = "".join(c for c in code.lower() if c.isalnum())
    return hashlib.sha256(clean.encode()).hexdigest()


# ---- encryption of TOTP secrets ------------------------------------------------------------
DEV_KEY_ID = "dev"
# Development and tests only: a fixed, published key. Refused when env is not "development" or
# "test", so a real deployment can never store secrets under it.
_DEV_KEY = hashlib.sha256(b"rasikh-development-only-mfa-key").digest()


def load_key(configured: str, env: str) -> tuple[str, bytes]:
    """(key id, 32-byte key) from settings.mfa_encryption_key ("<id>:<base64 of 32 bytes>")."""
    if configured:
        try:
            key_id, b64 = configured.split(":", 1)
            key = base64.b64decode(b64, validate=True)
        except ValueError as exc:
            raise MfaKeyError("mfa_encryption_key must look like 'k1:<base64 of 32 bytes>'") \
                from exc
        if len(key) != 32 or not key_id or len(key_id) > 16:
            raise MfaKeyError("mfa_encryption_key must hold a 32-byte key and a short id")
        return key_id, key
    if env in ("development", "test"):
        return DEV_KEY_ID, _DEV_KEY
    raise MfaKeyError("Set EXAMUTOR_MFA_ENCRYPTION_KEY before staff can add an authenticator.")


def encrypt(key: bytes, secret: bytes, user_id: str) -> bytes:
    nonce = secrets.token_bytes(12)
    # The user id is bound as associated data: a row copied to another user does not decrypt.
    return nonce + AESGCM(key).encrypt(nonce, secret, user_id.encode())


def decrypt(key: bytes, blob: bytes, user_id: str) -> bytes:
    return AESGCM(key).decrypt(blob[:12], blob[12:], user_id.encode())
