"""Tenant-scoped queries: every school-owned row carries an organisation id, and every read of
such rows goes through `scoped()` so school A can never read school B (invariant 7)."""

from collections.abc import Collection
from typing import Any, TypeVar
from uuid import UUID

from sqlalchemy import Select, false
from sqlalchemy.orm import Mapped

T = TypeVar("T", bound=tuple[Any, ...])

ORG_COLUMN = "organisation_id"  # the column name every school-owned table uses


def scoped[T: tuple[Any, ...]](
    stmt: Select[T], org_column: Mapped[UUID], allowed: Collection[UUID]
) -> Select[T]:
    """Restrict `stmt` to rows whose organisation is in `allowed`. An empty set matches nothing,
    so a caller who forgot to look up memberships sees no data rather than everyone's."""
    if not allowed:
        return stmt.where(false())
    return stmt.where(org_column.in_(list(allowed)))
