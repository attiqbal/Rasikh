"""Nightly B8 work, run by the retention job (app/privacy/job.py): retention of reach checks,
join clicks and unmatched attendance names, and welfare flags for pupils not reached for the
set number of school days."""

from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.modules.continuity import service as cs
from app.modules.identity.service import IdentityService
from app.modules.meetings import service as ms
from app.modules.meetings.ports import SchoolsB8Directory
from app.modules.schools.service import Schools


def nightly(db: Session, identity: IdentityService, now: datetime) -> dict[str, Any]:
    schools = Schools(db, identity)
    directory = SchoolsB8Directory(schools)
    meetings = ms.MeetingsService(db, directory, schools.store)
    continuity = cs.ContinuityService(db, directory, schools.store, meetings)
    return {"reach_checks_deleted": cs.purge_expired(db, now),
            "meeting_rows_deleted": ms.purge_expired(db, now),
            "welfare_flags_raised": cs.raise_all_due_flags(db, continuity, now)}
