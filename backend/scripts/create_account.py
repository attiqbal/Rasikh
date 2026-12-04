"""Make or repair Examutor accounts on the private server, without email.

Until an email provider is chosen, verification and reset emails are never delivered, so the
server owner creates accounts for approved people here (wrapped by deploy/account.sh). It goes
through the normal IdentityService flows, capturing the one-time links in memory instead of
sending them, so nothing bypasses the usual checks, consent records or audit log.

  python -m scripts.create_account create <email> <student nickname> [13-15|16-17|18+]
  python -m scripts.create_account reset-password <email>
  python -m scripts.create_account make-admin <email>
  python -m scripts.create_account reopen <email>

The password is generated, shown once, and only its hash is stored. make-admin opens Admin
(packages, prices and voucher codes) to an existing account; it is recorded in the audit log.
reopen undoes a closed account while its data is still there (14 days from closing), for someone
who wrote to support from the account's address; it is recorded in the audit log too.
"""

import re
import secrets
import sys

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings, get_settings
from app.core.email import FakeEmailSender
from app.db import make_engine
from app.modules.admin_audit import service as audit
from app.modules.identity.models import User
from app.modules.identity.retention import AccountRetention
from app.modules.identity.service import IdentityService, normalise_email

WORDS = ("amber", "brisk", "cedar", "delta", "ember", "fable", "grove", "harbor", "indigo",
         "jolly", "kite", "lunar", "maple", "nimbus", "orbit", "pebble", "quartz", "river",
         "summit", "tidal", "umber", "violet", "willow", "zephyr")


def new_password() -> str:
    """Four random words and a number: about 28 bits (4 of 24 words, 3 digits). A shown-once
    owner-made password behind login rate limits; the person should change it."""
    return "-".join(secrets.choice(WORDS) for _ in range(4)) + f"-{secrets.randbelow(900) + 100}"


def _token(mail: FakeEmailSender) -> str:
    found = re.search(r"token=(\S+)", mail.sent[-1].text) if mail.sent else None
    if not found:
        raise RuntimeError("no one-time link was produced")
    return found.group(1)


def create(db: Session, settings: Settings, email: str, nickname: str,
           age_band: str = "16-17") -> str:
    """New verified guardian with one consented student (AI tutor on). Returns the password."""
    email = normalise_email(email)
    if db.scalar(select(User).where(User.email == email)) is not None:
        raise SystemExit(f"{email} already has an account. Use reset-password instead.")
    mail = FakeEmailSender()
    svc = IdentityService(db, mail, settings)
    password = new_password()
    # The owner creates these accounts for named adults who agreed to the private test.
    svc.register_guardian(email, password, True, True)
    svc.verify_email(_token(mail))
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        raise RuntimeError("the account was not created")
    profile = svc.create_student(user, nickname, age_band)
    svc.confirm_guardian_consent(_token(mail))
    svc.set_optional_consent(user, profile.id, "ai_tutor", True)
    return password


def reset_password(db: Session, settings: Settings, email: str) -> str:
    """New password for an existing account; signs it out everywhere. Returns the password."""
    email = normalise_email(email)
    if db.scalar(select(User).where(User.email == email)) is None:
        raise SystemExit(f"No account for {email}.")
    mail = FakeEmailSender()
    svc = IdentityService(db, mail, settings)
    svc.request_password_reset(email)
    password = new_password()
    svc.reset_password(_token(mail), password)
    return password


def make_admin(db: Session, email: str) -> None:
    """Give an existing account the owner's Admin pages. Recorded in the audit log."""
    user = db.scalar(select(User).where(User.email == normalise_email(email)))
    if user is None:
        raise SystemExit(f"No account for {email}.")
    if user.role != "admin":
        user.role = "admin"
        audit.record(db, None, "identity.made_admin", "user", str(user.id), {"by": "server"})


def reopen(db: Session, settings: Settings, email: str) -> None:
    """Reopen an account that was closed and not yet erased."""
    user = db.scalar(select(User).where(User.email == normalise_email(email)))
    if user is None:
        raise SystemExit(f"No account for {email} (a closed account is erased after 14 days).")
    try:
        AccountRetention(IdentityService(db, FakeEmailSender(), settings)).reopen(user)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc


def main(argv: list[str]) -> None:
    usage = __doc__.split("\n\n")[2] if __doc__ else ""
    if len(argv) < 2:
        raise SystemExit(usage)
    settings = get_settings()
    with sessionmaker(make_engine())() as db:
        if argv[0] == "make-admin" and len(argv) == 2:
            make_admin(db, argv[1])
            db.commit()
            print(f"\n  {normalise_email(argv[1])} can now open Admin (sign out and in again).\n")
            return
        if argv[0] == "reopen" and len(argv) == 2:
            reopen(db, settings, argv[1])
            db.commit()
            print(f"\n  {normalise_email(argv[1])} is open again and can sign in.\n")
            return
        if argv[0] == "create" and len(argv) in (3, 4):
            password = create(db, settings, argv[1], argv[2], *argv[3:])
        elif argv[0] == "reset-password" and len(argv) == 2:
            password = reset_password(db, settings, argv[1])
        else:
            raise SystemExit(usage)
        db.commit()
    print(f"\n  Examutor sign-in: {normalise_email(argv[1])}\n  Password: {password}\n"
          "  (shown once; send it privately)\n")


if __name__ == "__main__":
    main(sys.argv[1:])
