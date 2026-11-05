"""Seed a private test database for the browser checks (never for production).

Creates a verified guardian with one consented student (AI tutor consent on) and imports a small
slice of the question bank as reviewed drafts, so the web app has something to show. Run after
`alembic upgrade head`, with EXAMUTOR_SERVE_UNREVIEWED_ITEMS=true on the API.
"""

import re
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.config import Settings
from app.core.email import FakeEmailSender
from app.db import make_engine
from app.modules.billing.models import Voucher
from app.modules.identity.models import User
from app.modules.identity.service import IdentityService
from app.modules.question_bank.importer import DEFAULT_DIR, import_items, load_dir

EMAIL = "e2e@example.com"
PASSWORD = "correct horse battery staple 42"  # noqa: S105 (throwaway test database only)


def _token(mail: FakeEmailSender) -> str:
    found = re.search(r"token=(\S+)", mail.sent[-1].text)
    if not found:
        raise RuntimeError("no token in the last email")
    return found.group(1)


def main() -> None:
    settings = Settings()
    mail = FakeEmailSender()
    with sessionmaker(make_engine())() as db:
        items: list[dict[str, Any]] = [
            i for i in load_dir(DEFAULT_DIR) if i["skill_id"] in ("MATH-ALG-01", "RW-SEC-01")]
        chosen = [i for i in items if i["section"] == "math"][:40]
        chosen += [i for i in items if i["section"] == "reading_writing"][:40]
        # A few data-table questions, so the browser checks can see a table laid out as a table.
        tables = [i for i in load_dir(DEFAULT_DIR)
                  if i["skill_id"] == "RW-IAI-03" and "|" in i.get("stimulus", "")]
        chosen += tables[:5]
        for item in chosen:
            item["status"] = "draft"
            item.setdefault("validation_results", {})["difficulty_basis"] = "reviewed"
        import_items(db, chosen)
        svc = IdentityService(db, mail, settings)
        svc.register_guardian(EMAIL, PASSWORD, True, True)
        svc.verify_email(_token(mail))
        user = db.scalar(select(User).where(User.email == EMAIL))
        if user is None:
            raise RuntimeError("the guardian was not created")
        profile = svc.create_student(user, "Sam", "16-17")
        svc.confirm_guardian_consent(_token(mail))
        svc.set_optional_consent(user, profile.id, "ai_tutor", True)
        # Admin too, so the browser checks can open Admin; and one free code for the Sprint plan.
        user.role = "admin"
        db.add(Voucher(code="E2E-FREE", kind="percent", value=100, package_ids=["sprint"],
                       starts_on=date.today(), note="browser checks"))
        db.commit()
        print(f"seeded {EMAIL} with student {profile.id} and {len(chosen)} questions")


if __name__ == "__main__":
    main()
