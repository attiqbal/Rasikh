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
    if _predictable(lowered):
        raise PasswordPolicyError("That password is too easy to guess. Pick something less "
                                  "guessable, such as a short sentence.")
    address = email.strip().lower()
    local = address.split("@")[0]
    if address and address in lowered:
        raise PasswordPolicyError("Do not include your email address in your password.")
    if len(local) >= 4 and local in lowered:
        raise PasswordPolicyError("Do not include your email name in your password.")


_ROWS = ("qwertyuiopasdfghjklzxcvbnm", "azertyuiopqsdfghjklmwxcvbn",
         "1234567890", "abcdefghijklmnopqrstuvwxyz")
_WALKS = tuple(r + r[::-1] for r in _ROWS) + tuple(
    "".join(rows) for rows in (("qwertyuiop", "asdfghjkl", "zxcvbnm"),
                               ("1qaz", "2wsx", "3edc", "4rfv", "5tgb", "6yhn", "7ujm")))


def _predictable(lowered: str) -> bool:
    """Keyboard rows, counting runs, one short unit repeated, and digits only: guessed first by
    anyone trying common patterns, and often missing from word lists."""
    if lowered.isdigit():
        return True
    for unit in range(1, 7):
        if len(lowered) % unit == 0 and lowered == lowered[:unit] * (len(lowered) // unit):
            return True
    core = lowered.strip("0123456789!@#$%^&*()_+-=. ")
    for walk in _WALKS:
        for text in (lowered, core):
            if len(text) >= 8 and text in walk:
                return True
    return _long_run(lowered)


def _long_run(text: str) -> bool:
    """Ten or more characters in a row that each step the same way (1234567890, abcdefghij)."""
    run, last = 1, 0
    for a, b in zip(text, text[1:], strict=False):
        step = 1 if (a, b) == ("9", "0") else ord(b) - ord(a)
        if step in (1, -1):
            run = run + 1 if step == last else 2
            last = step
        else:
            run, last = 1, 0
        if run >= 10:
            return True
    return False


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
