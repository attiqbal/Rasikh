"""A small Stripe client over plain HTTPS (httpx), like the email senders: no extra dependency.

Only what checkout needs: create a Checkout Session, read one back, and verify the signature of a
webhook. Every call carries an Idempotency-Key where it creates something, so a retry cannot charge
twice. The secret key and the webhook secret come from the environment and are never logged.
"""

import hashlib
import hmac
import time
from typing import Any, Protocol
from urllib.parse import urlencode

import httpx

API = "https://api.stripe.com/v1"


class StripeError(RuntimeError):
    """Stripe did not accept the request, or could not be reached."""


class BadSignature(Exception):
    """The webhook was not signed by Stripe with our secret, or is too old."""


class StripeApi(Protocol):
    def create_checkout_session(
        self, params: dict[str, Any], idempotency_key: str) -> dict[str, Any]: ...
    def retrieve_checkout_session(self, session_id: str) -> dict[str, Any]: ...
    def create_refund(self, payment_intent: str, idempotency_key: str) -> dict[str, Any]: ...


def flatten(params: dict[str, Any], prefix: str = "") -> list[tuple[str, str]]:
    """Stripe's form encoding: nested dicts become a[b][c], lists become a[0][b]."""
    out: list[tuple[str, str]] = []
    for key, value in params.items():
        name = f"{prefix}[{key}]" if prefix else str(key)
        if isinstance(value, dict):
            out += flatten(value, name)
        elif isinstance(value, (list, tuple)):
            out += flatten({str(i): v for i, v in enumerate(value)}, name)
        elif isinstance(value, bool):
            out.append((name, "true" if value else "false"))
        elif value is not None:
            out.append((name, str(value)))
    return out


class HttpStripe:
    def __init__(self, secret_key: str, client: httpx.Client | None = None) -> None:
        self._key = secret_key
        self._client = client or httpx.Client(timeout=20.0)

    def _call(self, method: str, path: str, data: list[tuple[str, str]] | None = None,
              idempotency_key: str | None = None) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self._key}"}
        if data is not None:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        try:
            resp = self._client.request(
                method, f"{API}{path}", headers=headers,
                content=urlencode(data) if data is not None else None)
        except httpx.HTTPError as exc:
            raise StripeError("Stripe could not be reached") from exc
        try:
            body = resp.json()
        except ValueError:
            body = {}
        if resp.status_code >= 300:
            err = body.get("error", {}) if isinstance(body, dict) else {}
            raise StripeError(f"Stripe refused the request ({resp.status_code}): "
                              f"{err.get('code') or err.get('type') or 'unknown'}")
        return body  # type: ignore[no-any-return]

    def create_checkout_session(
            self, params: dict[str, Any], idempotency_key: str) -> dict[str, Any]:
        return self._call("POST", "/checkout/sessions", flatten(params), idempotency_key)

    def retrieve_checkout_session(self, session_id: str) -> dict[str, Any]:
        return self._call("GET", f"/checkout/sessions/{session_id}")


    def create_refund(self, payment_intent: str, idempotency_key: str) -> dict[str, Any]:
        """Refund the whole payment. Owner-only, from Admin; the key makes a retry refund once."""
        return self._call("POST", "/refunds", flatten({"payment_intent": payment_intent}),
                          idempotency_key)


def verify_signature(payload: bytes, header: str, secret: str, tolerance: int = 300,
                     at: float | None = None) -> None:
    """Check a `Stripe-Signature` header (t=timestamp,v1=hmac). Raises BadSignature."""
    if not secret or not header:
        raise BadSignature("missing signature or secret")
    parts = [p.split("=", 1) for p in header.split(",") if "=" in p]
    stamps = [v for k, v in parts if k == "t"]
    sigs = [v for k, v in parts if k == "v1"]
    if not stamps or not sigs:
        raise BadSignature("malformed signature header")
    try:
        stamp = int(stamps[0])
    except ValueError as exc:
        raise BadSignature("malformed timestamp") from exc
    if abs((at if at is not None else time.time()) - stamp) > tolerance:
        raise BadSignature("timestamp outside tolerance")
    expected = hmac.new(secret.encode(), f"{stamp}.".encode() + payload, hashlib.sha256).hexdigest()
    if not any(hmac.compare_digest(expected, s) for s in sigs):
        raise BadSignature("signature mismatch")
