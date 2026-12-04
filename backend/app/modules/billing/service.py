"""billing service: packages, voucher codes and what each student has.

Every decision here is deterministic server code (invariant 1): which package a code works on,
how much it takes off, whether it is still valid on today's server date (invariant 5), and what a
student may use. A student is reached only through identity's ownership check (invariant 7).
Using the same code twice for the same student returns the first result (invariant 6).

A code that makes a package free is used here. A code for part of the price is applied at
Stripe checkout (billing.payments).
"""

import re
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.admin_audit import service as audit
from app.modules.billing import notify, siblings
from app.modules.billing.models import Grant, Order, Package, Redemption, Setting, Voucher
from app.modules.identity.models import StudentProfile, User
from app.modules.identity.service import IdentityService

# What a package can unlock. The labels are what the owner sees in Admin.
FEATURES: dict[str, str] = {
    "study_plan:sprint": "Sprint study plan",
    "study_plan:prep": "Prep study plan",
    "study_plan:mastery": "Mastery study plan",
    "ai_tutor": "AI tutor",
    "graphing_calculator": "Graphing calculator (Desmos)",
    "extra_mocks": "Extra mocks",
}
CODE_RE = re.compile(r"^[A-Z0-9][A-Z0-9-]{2,31}$")
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O or 1/I


class NotFound(Exception):
    pass


class Forbidden(Exception):
    pass


class BadRequest(Exception):
    pass


def now() -> datetime:
    return datetime.now(UTC)


def today() -> date:
    return now().date()


def escape_like(text: str) -> str:
    """Make `%` and `_` in a search box mean themselves (use with ilike(..., escape="\\"))."""
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def money(db: Session) -> dict[str, int]:
    """What customers paid, less refunds, and how many orders are in each state."""
    gross = db.scalar(select(func.coalesce(func.sum(Order.amount_cents - Order.refunded_cents), 0))
                      .where(Order.status.in_(("paid", "paid_unfulfilled")))) or 0
    counts = dict(db.execute(select(Order.status, func.count()).group_by(Order.status)).all())
    return {"revenue_cents": int(gross), "paid": counts.get("paid", 0),
            "needs_attention": counts.get("paid_unfulfilled", 0),
            "refunded": counts.get("refunded", 0), "disputed": counts.get("disputed", 0),
            "pending": counts.get("pending", 0)}


def normalise_code(raw: str) -> str:
    return re.sub(r"\s+", "", raw).upper()


@dataclass
class Quote:
    voucher: Voucher
    package: Package
    discount_cents: int

    @property
    def to_pay_cents(self) -> int:
        return max(0, self.package.price_cents - self.discount_cents)

    def as_dict(self) -> dict[str, Any]:
        return {"code": self.voucher.code, "package_id": self.package.id,
                "package_name": self.package.name, "price_cents": self.package.price_cents,
                "discount_cents": self.discount_cents, "to_pay_cents": self.to_pay_cents,
                "free": self.to_pay_cents == 0}


def package_dict(p: Package) -> dict[str, Any]:
    return {"id": p.id, "kind": p.kind, "name": p.name, "label": p.label, "summary": p.summary,
            "price_cents": p.price_cents, "access_days": p.access_days, "features": p.features,
            "bullets": p.bullets, "highlight": p.highlight, "active": p.active, "sort": p.sort}


def voucher_status(v: Voucher, on: date) -> str:
    if not v.active:
        return "off"
    if v.starts_on > on:
        return "scheduled"
    if v.ends_on is not None and v.ends_on < on:
        return "expired"
    if v.max_uses and v.uses >= v.max_uses:
        return "used_up"
    return "live"


def voucher_dict(v: Voucher, on: date) -> dict[str, Any]:
    return {"id": str(v.id), "code": v.code, "kind": v.kind, "value": v.value,
            "package_ids": v.package_ids, "starts_on": v.starts_on.isoformat(),
            "ends_on": v.ends_on.isoformat() if v.ends_on else None, "max_uses": v.max_uses,
            "uses": v.uses, "note": v.note, "active": v.active,
            "status": voucher_status(v, on)}


def active_features(db: Session, student_id: UUID) -> set[str]:
    """Everything a student's current packages unlock, by server time."""
    at = now()
    rows = db.scalars(select(Grant.features).where(
        Grant.student_profile_id == student_id, Grant.revoked_at.is_(None),
        Grant.starts_at <= at, (Grant.ends_at.is_(None)) | (Grant.ends_at > at)))
    return {f for feats in rows for f in feats}


class BillingService:
    def __init__(self, db: Session, identity: IdentityService) -> None:
        self.db = db
        self.identity = identity

    # ------------------------------------------------------------------ public
    def packages(self, include_inactive: bool = False) -> list[Package]:
        q = select(Package).order_by(Package.sort, Package.id)
        if not include_inactive:
            q = q.where(Package.active.is_(True))
        return list(self.db.scalars(q))

    def quote(self, raw_code: str, package_id: str) -> Quote:
        """What a code takes off a package today. Raises BadRequest with a plain reason."""
        code = normalise_code(raw_code)
        v = self.db.scalar(select(Voucher).where(Voucher.code == code)) if code else None
        if v is None:
            raise BadRequest("We don't know that code. Check it and try again.")
        status = voucher_status(v, today())
        if status != "live":
            raise BadRequest({
                "off": "That code has been switched off.",
                "scheduled": f"That code starts on {v.starts_on:%d %B %Y}.",
                "expired": "That code has expired.",
                "used_up": "That code has been used as many times as it allows.",
            }[status])
        pkg = self.db.get(Package, package_id)
        if pkg is None or not pkg.active or pkg.kind == "free":
            raise BadRequest("Choose a package first.")
        if v.package_ids and pkg.id not in v.package_ids:
            names = [p.name for p in self.packages(True) if p.id in v.package_ids]
            raise BadRequest(f"That code works on {', '.join(names) or 'other packages'}.")
        off = (pkg.price_cents * v.value + 99) // 100 if v.kind == "percent" else v.value
        return Quote(v, pkg, min(off, pkg.price_cents))

    # ----------------------------------------------------------------- student
    def student_packages(self, user: User, student_id: UUID) -> dict[str, Any]:
        profile = self.identity.owned_profile(user, student_id)
        at = now()
        grants = self.db.scalars(select(Grant).where(
            Grant.student_profile_id == profile.id, Grant.revoked_at.is_(None))
            .order_by(Grant.starts_at.desc()))
        current: list[dict[str, Any]] = []
        past: list[dict[str, Any]] = []
        for g in grants:
            (past if g.ends_at is not None and g.ends_at <= at else current).append(g.as_dict())
        return {"current": current, "past": past,
                "features": sorted(active_features(self.db, profile.id)),
                "siblings_discount": siblings.offer(
                    self.db, profile.id, self.identity.family_profile_ids(profile),
                    self.packages())}

    def redeem(self, user: User, student_id: UUID, raw_code: str,
               package_id: str) -> tuple[dict[str, Any], bool]:
        """Use a code that makes a package free. Returns (grant, created)."""
        profile = self.identity.owned_profile(user, student_id)
        code = normalise_code(raw_code)
        earlier = self.db.scalar(
            select(Grant).join(Redemption, Grant.redemption_id == Redemption.id)
            .join(Voucher, Redemption.voucher_id == Voucher.id)
            .where(Voucher.code == code, Redemption.student_profile_id == profile.id))
        if earlier is not None:
            if earlier.package_id != package_id:
                raise BadRequest(f"That code has already been used for this student, on "
                                 f"{earlier.package_name}.")
            return earlier.as_dict(), False
        q = self.quote(code, package_id)
        if q.to_pay_cents > 0:
            raise BadRequest(
                f"This code takes {_usd(q.discount_cents)} off {q.package.name}. Use Pay to "
                "buy it with the code applied.")
        claim = self.db.begin_nested()
        taken = self.db.execute(
            update(Voucher).where(Voucher.id == q.voucher.id,
                                  (Voucher.max_uses == 0) | (Voucher.uses < Voucher.max_uses))
            .values(uses=Voucher.uses + 1))
        if taken.rowcount != 1:  # type: ignore[attr-defined]
            claim.rollback()
            raise BadRequest("That code has been used as many times as it allows.")
        red = Redemption(voucher_id=q.voucher.id, user_id=user.id, student_profile_id=profile.id,
                         package_id=q.package.id, price_cents=q.package.price_cents,
                         discount_cents=q.discount_cents)
        self.db.add(red)
        try:
            self.db.flush()
        except IntegrityError:  # the same code for the same student, at the same moment
            claim.rollback()
            return self.redeem(user, student_id, code, package_id)
        grant = self._grant(profile.id, q.package, "voucher", redemption_id=red.id)
        claim.commit()
        audit.record(self.db, user.id, "billing.voucher_redeemed", "student_profile",
                     str(profile.id), {"code": q.voucher.code, "package": q.package.id})
        self._tell_access(profile, grant, "A voucher code")
        return grant.as_dict(), True

    def _grant(self, student_id: UUID, pkg: Package, source: str,
               redemption_id: UUID | None = None, granted_by: UUID | None = None) -> Grant:
        start = now()
        # Buying a package the student already has adds to it: the new period starts when the
        # current one ends, so nobody loses days to a second purchase.
        current_end = self.db.scalar(select(func.max(Grant.ends_at)).where(
            Grant.student_profile_id == student_id, Grant.package_id == pkg.id,
            Grant.revoked_at.is_(None), Grant.ends_at > start))
        if current_end is not None and pkg.access_days:
            start = current_end
        g = Grant(student_profile_id=student_id, package_id=pkg.id, package_name=pkg.name,
                  features=list(pkg.features), source=source, redemption_id=redemption_id,
                  granted_by=granted_by, starts_at=start,
                  ends_at=start + timedelta(days=pkg.access_days) if pkg.access_days else None)
        self.db.add(g)
        self.db.flush()
        return g

    def _tell_access(self, profile: StudentProfile, grant: Grant, source: str) -> None:
        """Email the guardian (or the student's own login) that a package is now active."""
        owner = self.db.get(User, profile.guardian_user_id or profile.login_user_id)
        if owner is None:
            return
        notify.send(self.identity.mailer, self.identity.settings, owner.email, "access_granted",
                    name=profile.nickname, plan=grant.package_name,
                    ends=notify.day(grant.ends_at), source=source)

    # ------------------------------------------------------------------- admin
    def _admin(self, user: User) -> None:
        if user.role != "admin":
            raise Forbidden

    def overview(self, user: User) -> dict[str, Any]:
        self._admin(user)
        at, on = now(), today()
        vouchers = list(self.db.scalars(select(Voucher)))
        active_grants = self.db.scalar(select(func.count()).select_from(Grant).where(
            Grant.revoked_at.is_(None), (Grant.ends_at.is_(None)) | (Grant.ends_at > at))) or 0
        return {
            "accounts": self.db.scalar(select(func.count()).select_from(User)) or 0,
            "students": self.db.scalar(select(func.count()).select_from(StudentProfile)) or 0,
            "students_with_package": self.db.scalar(
                select(func.count(func.distinct(Grant.student_profile_id))).where(
                    Grant.revoked_at.is_(None),
                    (Grant.ends_at.is_(None)) | (Grant.ends_at > at))) or 0,
            "active_packages": active_grants,
            "codes_used": self.db.scalar(select(func.count()).select_from(Redemption)) or 0,
            "discount_cents": self.db.scalar(select(func.sum(Redemption.discount_cents))) or 0,
            "live_codes": sum(voucher_status(v, on) == "live" for v in vouchers),
            "all_codes": len(vouchers),
            **money(self.db),
        }

    def siblings_discount(self, user: User) -> dict[str, Any]:
        self._admin(user)
        return {"percent": siblings.percent(self.db), "rule": siblings.RULE,
                "max_percent": siblings.MAX_PERCENT}

    def set_siblings_discount(self, user: User, percent: int) -> dict[str, Any]:
        """Set the percent (0 switches the discount off). Saving the same value twice changes
        nothing (invariant 6)."""
        self._admin(user)
        before = siblings.percent(self.db)
        if percent != before or self.db.get(Setting, siblings.KEY) is None:
            siblings.set_percent(self.db, percent, user.id)
            audit.record(self.db, user.id, "billing.siblings_discount_set", "billing_settings",
                         siblings.KEY, {"from": before, "to": percent})
        return self.siblings_discount(user)

    def save_packages(self, user: User, rows: list[dict[str, Any]]) -> list[Package]:
        """Edit packages in place and add new ones. Students keep what they already have."""
        self._admin(user)
        known = {p.id: p for p in self.packages(True)}
        changes: dict[str, Any] = {}
        for row in rows:
            unknown = set(row["features"]) - set(FEATURES)
            if unknown:
                raise BadRequest(f"Unknown feature: {', '.join(sorted(unknown))}")
            p = known.get(row["id"])
            if p is None:
                if row["kind"] == "free":
                    raise BadRequest("There is only one free tier.")
                p = Package(id=row["id"], kind=row["kind"])
                self.db.add(p)
            elif p.kind == "free":
                row = {**row, "price_cents": 0, "access_days": None, "features": [],
                       "active": True}
            before = {f: getattr(p, f, None) for f in ("price_cents", "access_days", "active")}
            for f in ("name", "label", "summary", "price_cents", "access_days", "features",
                      "bullets", "highlight", "active", "sort"):
                setattr(p, f, row[f])
            after = {f: getattr(p, f) for f in before}
            if before != after:
                changes[p.id] = {"before": before, "after": after}
        self.db.flush()
        audit.record(self.db, user.id, "billing.packages_saved", "billing_packages", "all",
                     {"ids": [r["id"] for r in rows], "changes": changes})
        return self.packages(True)

    def vouchers(self, user: User) -> list[dict[str, Any]]:
        self._admin(user)
        on = today()
        return [voucher_dict(v, on) for v in
                self.db.scalars(select(Voucher).order_by(Voucher.created_at.desc()))]

    def create_voucher(self, user: User, data: dict[str, Any]) -> dict[str, Any]:
        self._admin(user)
        code = normalise_code(data.get("code") or "") or self._random_code()
        if not CODE_RE.match(code):
            raise BadRequest("A code is 3 to 32 letters, numbers or dashes.")
        if self.db.scalar(select(Voucher).where(Voucher.code == code)) is not None:
            raise BadRequest(f"{code} already exists. Pick another code.")
        v = Voucher(code=code, created_by=user.id)
        self._apply(v, data)
        self.db.add(v)
        self.db.flush()
        audit.record(self.db, user.id, "billing.voucher_created", "billing_voucher", str(v.id),
                     {"code": code})
        return voucher_dict(v, today())

    def update_voucher(self, user: User, voucher_id: UUID, data: dict[str, Any]) -> dict[str, Any]:
        self._admin(user)
        v = self.db.get(Voucher, voucher_id)
        if v is None:
            raise NotFound
        if v.uses and (data["kind"] != v.kind or data["value"] != v.value):
            raise BadRequest("This code has been used, so its discount stays as it is. "
                             "Duplicate it to offer a different discount.")
        self._apply(v, data)
        self.db.flush()
        audit.record(self.db, user.id, "billing.voucher_updated", "billing_voucher", str(v.id),
                     {"code": v.code, "active": v.active})
        return voucher_dict(v, today())

    def delete_voucher(self, user: User, voucher_id: UUID) -> None:
        self._admin(user)
        v = self.db.get(Voucher, voucher_id)
        if v is None:
            raise NotFound
        if v.uses:
            raise BadRequest("This code has been used, so it is kept for the record. "
                             "Switch it off instead.")
        audit.record(self.db, user.id, "billing.voucher_deleted", "billing_voucher", str(v.id),
                     {"code": v.code})
        self.db.delete(v)
        self.db.flush()

    def _apply(self, v: Voucher, data: dict[str, Any]) -> None:
        kind, value = data["kind"], int(data["value"])
        if kind not in ("percent", "amount") or value <= 0 or (kind == "percent" and value > 100):
            raise BadRequest("A discount is 1 to 100 percent, or an amount above zero.")
        ids = list(dict.fromkeys(data.get("package_ids") or []))
        sold = {p.id for p in self.packages(True) if p.kind != "free"}
        if set(ids) - sold:
            raise BadRequest("A code can only work on paid packages.")
        starts = data.get("starts_on") or today()
        ends = data.get("ends_on")
        if ends is not None and ends < starts:
            raise BadRequest("The end date can't be before the start date.")
        v.kind, v.value, v.package_ids = kind, value, ids
        v.starts_on, v.ends_on = starts, ends
        v.max_uses = max(0, int(data.get("max_uses") or 0))
        v.note = (data.get("note") or "")[:120]
        v.active = bool(data.get("active", True))

    def _random_code(self) -> str:
        import secrets

        while True:
            code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(8))
            if self.db.scalar(select(Voucher).where(Voucher.code == code)) is None:
                return code

    def students(self, user: User, search: str = "", limit: int = 50,
                 offset: int = 0) -> list[dict[str, Any]]:
        """Accounts and their students, with what each student has. Newest first, one page."""
        self._admin(user)
        q = select(User).order_by(User.created_at.desc(), User.id)
        if search.strip():
            q = q.where(User.email.ilike(f"%{escape_like(search.strip())}%", escape="\\"))
        users = list(self.db.scalars(q.limit(min(max(limit, 1), 100)).offset(max(offset, 0))))
        ids = [u.id for u in users]
        profiles = list(self.db.scalars(select(StudentProfile).where(
            StudentProfile.guardian_user_id.in_(ids) | StudentProfile.login_user_id.in_(ids))
        )) if ids else []
        at = now()
        by_profile: dict[Any, list[Grant]] = {}
        if profiles:
            for g in self.db.scalars(select(Grant).where(
                    Grant.student_profile_id.in_([p.id for p in profiles]),
                    Grant.revoked_at.is_(None),
                    (Grant.ends_at.is_(None)) | (Grant.ends_at > at))):
                by_profile.setdefault(g.student_profile_id, []).append(g)
        out = []
        for u in users:
            kids = [{"id": str(p.id), "nickname": p.nickname, "age_band": p.age_band,
                     "packages": [g.as_dict() for g in by_profile.get(p.id, [])]}
                    for p in profiles if u.id in (p.guardian_user_id, p.login_user_id)]
            out.append({"id": str(u.id), "email": u.email, "role": u.role,
                        "account_type": u.account_type, "status": u.status,
                        "created_at": u.created_at.isoformat(), "students": kids})
        return out

    def give(self, user: User, student_id: UUID, package_id: str) -> dict[str, Any]:
        self._admin(user)
        profile = self.db.get(StudentProfile, student_id)
        pkg = self.db.get(Package, package_id)
        if profile is None or pkg is None or pkg.kind == "free":
            raise NotFound
        g = self._grant(profile.id, pkg, "admin", granted_by=user.id)
        audit.record(self.db, user.id, "billing.package_given", "student_profile",
                     str(profile.id), {"package": pkg.id})
        self._tell_access(profile, g, "Given by Examutor")
        return g.as_dict()

    def take_back(self, user: User, grant_id: UUID) -> None:
        self._admin(user)
        g = self.db.get(Grant, grant_id)
        if g is None:
            raise NotFound
        if g.revoked_at is None:
            g.revoked_at = now()
            audit.record(self.db, user.id, "billing.package_taken_back", "student_profile",
                         str(g.student_profile_id), {"package": g.package_id})
        self.db.flush()

    def codes_used(self, user: User) -> list[dict[str, Any]]:
        self._admin(user)
        rows = self.db.execute(
            select(Redemption, Voucher.code, User.email, StudentProfile.nickname)
            .join(Voucher, Redemption.voucher_id == Voucher.id)
            .join(User, Redemption.user_id == User.id)
            .join(StudentProfile, Redemption.student_profile_id == StudentProfile.id)
            .order_by(Redemption.created_at.desc()).limit(200))
        return [{"id": str(r.id), "code": code, "email": email, "student": nick,
                 "package_id": r.package_id, "price_cents": r.price_cents,
                 "discount_cents": r.discount_cents, "at": r.created_at.isoformat()}
                for r, code, email, nick in rows]


def _usd(cents: int) -> str:
    return f"USD {cents // 100}" if cents % 100 == 0 else f"USD {cents / 100:.2f}"
