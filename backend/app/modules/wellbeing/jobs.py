"""The nightly step that deletes wellbeing answers past the time a school keeps them."""

from datetime import datetime

from sqlalchemy.orm import Session

from app.modules.identity.service import IdentityService
from app.modules.schools.service import Schools
from app.modules.wellbeing.ports import SchoolsWellbeingDirectory
from app.modules.wellbeing.service import WellbeingService


def purge_answers(db: Session, identity: IdentityService, now: datetime) -> int:
    schools = Schools(db, identity)
    return WellbeingService(db, SchoolsWellbeingDirectory(schools), schools.store
                            ).purge_expired(now)
