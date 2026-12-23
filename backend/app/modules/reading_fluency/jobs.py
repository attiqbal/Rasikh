"""The nightly step that deletes recordings past their time or whose consent was withdrawn."""

from datetime import datetime

from sqlalchemy.orm import Session

from app.modules.identity.service import IdentityService
from app.modules.reading_fluency.ports import (
    FileAudio,
    SchoolsDirectory,
    SchoolsGuardians,
    SchoolsPupilConsent,
)
from app.modules.reading_fluency.service import ReadingFluencyService
from app.modules.schools.service import Schools


def purge_recordings(db: Session, identity: IdentityService, now: datetime) -> int:
    schools = Schools(db, identity)
    return ReadingFluencyService(
        db, SchoolsDirectory(schools), schools.store, SchoolsGuardians(schools),
        SchoolsPupilConsent(db), FileAudio(db)).purge_recordings(now)
