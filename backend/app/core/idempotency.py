"""Idempotent execution of state-changing requests (invariant 6).

The first call with a given (user, key) runs and stores its response; a retry with the same
request returns the stored response; reusing a key for a different request is an error.

The key is claimed before the action runs, so two copies of a request sent at the same time
(a double tap, React running an effect twice in development) cannot both run: the second waits
for the first to commit and then returns its stored response.
"""

import hashlib
import json
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy.dialects.postgresql import insert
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
    now = datetime.now(UTC)
    # A savepoint, so a failed action also releases the key (the caller may keep its transaction).
    claim = session.begin_nested()
    # Claim the key. If another transaction holds it, this blocks until that one ends.
    session.execute(
        insert(IdempotencyKey)
        .values(user_id=user_id, key=key, method=method, path=path,
                request_hash=digest, expires_at=now + TTL)
        .on_conflict_do_nothing(index_elements=[IdempotencyKey.user_id, IdempotencyKey.key])
    )
    row = session.get(IdempotencyKey, (user_id, key), populate_existing=True)
    if row is None:  # pragma: no cover - the insert above guarantees a row
        raise RuntimeError("idempotency key was not claimed")
    try:
        if row.expires_at > now:
            if row.request_hash != digest:
                raise IdempotencyConflict(key)
            if row.status_code is not None and row.response_body is not None:
                claim.commit()
                return row.status_code, row.response_body
        status, body_out = action()
        row.method, row.path = method, path
        row.request_hash, row.status_code, row.response_body = digest, status, body_out
        row.expires_at = now + TTL
        session.flush()
    except BaseException:
        claim.rollback()
        raise
    claim.commit()
    return status, body_out
