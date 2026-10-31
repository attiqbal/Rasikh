"""Password hashing and policy, one-time tokens.

Policy follows NIST SP 800-63B Rev. 4 as summarised in docs/architecture/BUILD_PLAN.md: at least
15 characters, long passwords and any Unicode accepted, a blocklist check, no composition rules,
no forced rotation. Hashing is Argon2id at OWASP's m=46 MiB, t=1, p=1 minimum.
"""

import hashlib
import secrets
from pathlib import Path

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

MIN_LENGTH = 15
MAX_LENGTH = 256

_hasher = PasswordHasher(time_cost=1, memory_cost=47104, parallelism=1)
_BLOCKLIST = frozenset(
    line.strip().lower()
    for line in (Path(__file__).with_name("common_passwords.txt")).read_text().splitlines()
    if line.strip()
)


class PasswordPolicyError(ValueError):
    pass


def check_password_policy(password: str, email: str = "") -> None:
    if len(password) < MIN_LENGTH:
        raise PasswordPolicyError(f"Use at least {MIN_LENGTH} characters. A short sentence works.")
    if len(password) > MAX_LENGTH:
        raise PasswordPolicyError(f"Use at most {MAX_LENGTH} characters.")
    lowered = password.lower()
    if lowered in _BLOCKLIST or len(set(lowered)) <= 3:
        raise PasswordPolicyError("That password is too common. Pick something less guessable.")
    local = email.split("@")[0].lower()
    if len(local) >= 4 and local in lowered:
        raise PasswordPolicyError("Do not include your email name in your password.")


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(stored_hash: str | None, password: str) -> bool:
    """Constant-work check: a missing user still costs one hash so timing does not leak."""
    if stored_hash is None:
        _hasher.hash(password)
        return False
    try:
        return _hasher.verify(stored_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def needs_rehash(stored_hash: str) -> bool:
    return _hasher.check_needs_rehash(stored_hash)


def new_token() -> str:
    return secrets.token_urlsafe(32)


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
