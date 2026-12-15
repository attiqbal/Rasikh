"""Builds the service for a database session and binds it to B0's `contracts.safeguarding`
slot, so B5 messages, B9 AI features and WS13 writing can raise flags without importing this
module. Imported by `app.modules.safeguarding` at package import."""

from collections.abc import Sequence
from datetime import UTC, datetime
from typing import TYPE_CHECKING
from uuid import UUID

from app.modules.contracts import safeguarding as contract

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

    from app.modules.safeguarding.service import SafeguardingService


def service_for(db: "Session") -> "SafeguardingService":
    from app.config import get_settings
    from app.core.email import build_email_sender
    from app.modules.identity.service import IdentityService
    from app.modules.safeguarding.ports import SchoolsSafeguardingDirectory
    from app.modules.safeguarding.service import SafeguardingService
    from app.modules.schools.service import Schools

    schools = Schools(db, IdentityService(db, build_email_sender(), get_settings()))
    return SafeguardingService(db, SchoolsSafeguardingDirectory(schools), schools.store)


class _Queue:
    def __init__(self, db: "Session") -> None:
        self.svc = service_for(db)

    def raise_flag(self, source: contract.FlagSource, subject_ids: Sequence[UUID],
                   reason: contract.FlagReason, excerpt_ref: contract.ExcerptRef | None, *,
                   organisation_id: UUID, raised_by: UUID | None = None,
                   note: str | None = None) -> contract.FlagReceipt:
        return self.svc.raise_flag(source, subject_ids, reason, excerpt_ref,
                                   organisation_id=organisation_id, raised_by=raised_by,
                                   note=note, now=datetime.now(UTC))


def bind() -> None:
    contract.QUEUE.bind(_Queue)

