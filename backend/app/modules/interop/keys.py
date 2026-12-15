"""Rasikh's signing keys for LTI (RS256) and Open Badges (EdDSA), and their public JWKS.

Private keys come only from the environment (config: `interop_lti_private_key`,
`interop_badge_private_key`). In development and tests, when none is set, a throwaway key is
made in memory at first use, so a restart invalidates earlier launches and badges: fine there,
never in production (`keys_for` refuses).
"""

import base64
import hashlib
import json
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ed25519, rsa
from jwt.algorithms import RSAAlgorithm

from app.config import Settings


class KeysMissing(RuntimeError):
    pass


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _kid(public_jwk: dict[str, Any]) -> str:
    canon = json.dumps({k: public_jwk[k] for k in sorted(public_jwk) if k != "kid"},
                       separators=(",", ":"))
    return _b64(hashlib.sha256(canon.encode()).digest())[:16]


@dataclass(frozen=True)
class Keys:
    lti: rsa.RSAPrivateKey
    badge: ed25519.Ed25519PrivateKey

    @property
    def lti_public_jwk(self) -> dict[str, Any]:
        jwk: dict[str, Any] = json.loads(RSAAlgorithm.to_jwk(self.lti.public_key()))
        jwk.update({"alg": "RS256", "use": "sig"})
        jwk["kid"] = _kid(jwk)
        return jwk

    @property
    def badge_public_jwk(self) -> dict[str, Any]:
        raw = self.badge.public_key().public_bytes(serialization.Encoding.Raw,
                                                   serialization.PublicFormat.Raw)
        jwk: dict[str, Any] = {"kty": "OKP", "crv": "Ed25519", "x": _b64(raw), "alg": "EdDSA",
                               "use": "sig"}
        jwk["kid"] = _kid(jwk)
        return jwk

    def jwks(self) -> dict[str, Any]:
        return {"keys": [self.lti_public_jwk, self.badge_public_jwk]}


def _load_rsa(pem: str) -> rsa.RSAPrivateKey:
    key = serialization.load_pem_private_key(pem.encode(), password=None)
    if not isinstance(key, rsa.RSAPrivateKey):
        raise KeysMissing("interop_lti_private_key must be an RSA key")
    return key


def _load_ed(pem: str) -> ed25519.Ed25519PrivateKey:
    key = serialization.load_pem_private_key(pem.encode(), password=None)
    if not isinstance(key, ed25519.Ed25519PrivateKey):
        raise KeysMissing("interop_badge_private_key must be an Ed25519 key")
    return key


@lru_cache(maxsize=4)
def _throwaway() -> Keys:
    return Keys(rsa.generate_private_key(public_exponent=65537, key_size=2048),
                ed25519.Ed25519PrivateKey.generate())


def keys_for(settings: Settings) -> Keys:
    if settings.interop_lti_private_key and settings.interop_badge_private_key:
        return Keys(_load_rsa(settings.interop_lti_private_key),
                    _load_ed(settings.interop_badge_private_key))
    if settings.env not in ("development", "test"):
        raise KeysMissing("LTI and badge signing keys must be set outside development")
    return _throwaway()


def api_base(settings: Settings) -> str:
    return (settings.interop_api_base_url or settings.public_base_url).rstrip("/")
