"""Idempotent execution of state-changing requests (invariant 6).

The first call with a given (user, key) runs and stores its response; a retry with the same
request returns the stored response; reusing a key for a different request is an error.
"""

import hashlib
import json
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.models import IdempotencyKey

TTL = timedelta(hours=24)


class IdempotencyConflict(Exception):
    """The key was already used for a different request."""


def request_hash(method: str, path: str, body: Any) -> str:
    blob = json.dumps([method, path, body], sort_keys=True, default=str)
    return hashlib.sha256(blob.encode()).hexdigest()


def run_once(
    session: Session,
    user_id: UUID,
    key: str,
    method: str,
    path: str,
    body: Any,
    action: Callable[[], tuple[int, dict[str, Any]]],
) -> tuple[int, dict[str, Any]]:
    digest = request_hash(method, path, body)
    row = session.get(IdempotencyKey, (user_id, key))
    now = datetime.now(UTC)
    if row is not None and row.expires_at > now:
        if row.request_hash != digest:
            raise IdempotencyConflict(key)
        if row.status_code is not None and row.response_body is not None:
            return row.status_code, row.response_body
    status, body_out = action()
    if row is None:
        row = IdempotencyKey(user_id=user_id, key=key, method=method, path=path,
                             request_hash=digest, expires_at=now + TTL)
        session.add(row)
    row.request_hash, row.status_code, row.response_body = digest, status, body_out
    row.expires_at = now + TTL
    session.flush()
    return status, body_out
