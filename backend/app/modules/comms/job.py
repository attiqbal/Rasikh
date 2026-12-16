"""The families-and-messages run (B5): deliver notifications whose time has come (quiet hours
and digests) and send weekly messages that teachers approved, once the school's send day comes.

    python -m app.modules.comms.job

Cron runs it every 15 minutes (deploy/family-messages.sh). Every step is safe to repeat; the
output holds counts only (invariant 8). Nothing unapproved is ever sent.
"""

import json
import sys
from datetime import UTC, datetime

from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings
from app.db import make_engine
from app.modules.comms.notifier import SqlNotifier
from app.modules.comms.ports import SchoolsCommsDirectory
from app.modules.comms.service import CommsService
from app.modules.identity.service import IdentityService
from app.modules.schools.service import Schools


def run(db: Session, now: datetime) -> dict[str, int]:
    from app.core.email import FakeEmailSender  # the job sends no email itself

    schools = Schools(db, IdentityService(db, FakeEmailSender(), get_settings()))
    svc = CommsService(db, SchoolsCommsDirectory(schools), schools.store)
    weekly = svc.send_due(now)  # queues notifications first, so this run delivers them
    out = SqlNotifier(db, settings_store=schools.store, clock=lambda: now).deliver_due()
    return {"weekly_sent": weekly, **out}


def main() -> int:
    factory = sessionmaker(bind=make_engine(get_settings().database_url))
    with factory() as db, db.begin():
        print(json.dumps(run(db, datetime.now(UTC))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
