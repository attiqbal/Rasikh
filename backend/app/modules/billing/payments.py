"""Paying for a package with Stripe Checkout.

The server decides everything (invariant 1): which package, the price, what a voucher code takes
off, and who may buy. The browser only receives a Stripe URL. A package is granted only when
Stripe's signed webhook says the money arrived and the amount matches the order, never because a
browser came back to the success page. Every webhook step is safe to repeat.
"""

import logging
from datetime import timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import func, select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import Settings
from app.modules.admin_audit import service as audit
from app.modules.billing import notify, siblings, usage
from app.modules.billing import service as bs
from app.modules.billing.models import Grant, Order, Package, Redemption, StripeEvent, Voucher
from app.modules.billing.service import BadRequest, BillingService
from app.modules.billing.stripe_client import StripeApi, StripeError
from app.modules.identity.models import StudentProfile, User
from app.modules.identity.service import IdentityService

log = logging.getLogger("examutor.payments")

MIN_CHARGE_CENTS = 50  # Stripe's smallest charge in USD
# The wording the buyer ticks before paying: access starts now, so the 14-day right to cancel
# digital content ends once it starts (UK Consumer Contracts Regulations 2013, reg. 37), and a
# package more than 20% used is not refunded (Terms 9.2 and 9.3). A change to that wording gets a
# new version here, in the web checkout and in the Terms together.
START_NOW_TERMS = "start-now-refund-v1"
REUSE_WINDOW = timedelta(minutes=30)  # a second click within this time gets the same Stripe page
DUPLICATE_WINDOW = timedelta(minutes=15)  # two paid orders for one package inside this: flag
STALE_AFTER = timedelta(hours=48)  # a pending order older than this is closed by the nightly job


def order_ref(order: Order) -> str:
    return "EX-" + str(order.id).replace("-", "")[:8].upper()


class PaymentsUnavailable(Exception):
    """Payments are not switched on (no Stripe key), or Stripe is down."""


class PaymentsService:
    def __init__(self, db: Session, identity: IdentityService, settings: Settings,
                 stripe: StripeApi | None) -> None:
        self.db = db
        self.identity = identity
        self.settings = settings
        self.stripe = stripe
        self.billing = BillingService(db, identity)
        self.mailer = identity.mailer

    @property
    def enabled(self) -> bool:
        return self.stripe is not None and bool(self.settings.stripe_secret_key)

    # ------------------------------------------------------------------- checkout
    def checkout(self, user: User, student_id: UUID, package_id: str,
                 raw_code: str | None, start_now: bool = False) -> dict[str, Any]:
        """Start a payment. Returns {"url": ...} to send the browser to Stripe, or, when a code
        makes the package free, {"free": True, "grant": ...} (no payment is needed)."""
        if not self.enabled:
            raise PaymentsUnavailable
        profile = self.identity.owned_profile(user, student_id)
        if not self.identity.has_consent(profile.id, "guardian_consent"):
            raise BadRequest(
                "A guardian needs to confirm this student before a package can be bought.")
        pkg = self.db.get(Package, package_id)
        if pkg is None or not pkg.active or pkg.kind == "free":
            raise BadRequest("Choose a package first.")
        # One checkout at a time per student and package, so a double click or a second tab waits
        # for the first and then gets the same order (invariant 6).
        self.db.execute(text("select pg_advisory_xact_lock(hashtextextended(:k, 0))"),
                        {"k": f"checkout:{profile.id}:{pkg.id}"})

        voucher: Voucher | None = None
        discount = 0
        if raw_code and raw_code.strip():
            code = bs.normalise_code(raw_code)
            used = self.db.scalar(select(Redemption.id).join(
                Voucher, Redemption.voucher_id == Voucher.id).where(
                Voucher.code == code, Redemption.student_profile_id == profile.id))
            if used is not None:
                raise BadRequest("That code has already been used for this student.")
            quote = self.billing.quote(code, pkg.id)
            voucher, discount = quote.voucher, quote.discount_cents
            self._reserve_use(voucher, profile.id)
            if quote.to_pay_cents == 0:
                grant, _ = self.billing.redeem(user, student_id, code, pkg.id)
                return {"free": True, "grant": grant}
        # The siblings discount never stacks with a code: the bigger of the two applies, and a
        # code that loses is not used up.
        kind = "voucher" if voucher else None
        family_off = self._siblings_discount(profile, pkg)
        if family_off and family_off >= discount:
            voucher, discount, kind = None, family_off, "siblings"
        amount = pkg.price_cents - discount
        if amount < MIN_CHARGE_CENTS:
            raise BadRequest("This package has no price set yet.")
        if not start_now:
            raise BadRequest("Tick the box to start access straight away before you pay.")

        earlier = self._reusable_order(user, profile, pkg, amount, voucher, kind)
        if earlier is not None:
            return {"url": earlier.stripe_url, "order_id": str(earlier.id),
                    "price_cents": earlier.price_cents, "discount_cents": earlier.discount_cents,
                    "discount_kind": earlier.discount_kind, "amount_cents": earlier.amount_cents}
        order = Order(user_id=user.id, student_profile_id=profile.id, package_id=pkg.id,
                      package_name=pkg.name, price_cents=pkg.price_cents,
                      discount_cents=discount, amount_cents=amount,
                      currency=self.settings.stripe_currency,
                      voucher_id=voucher.id if voucher else None, discount_kind=kind,
                      discount_rule=siblings.RULE if kind == "siblings" else None,
                      start_now_terms=START_NOW_TERMS)
        self.db.add(order)
        self.db.flush()
        base = self.settings.public_base_url.rstrip("/")
        params: dict[str, Any] = {
            "mode": "payment",
            "client_reference_id": str(order.id),
            "customer_email": user.email,
            "line_items": [{
                "quantity": 1,
                "price_data": {
                    "currency": order.currency,
                    "unit_amount": amount,
                    "product_data": {
                        "name": f"Examutor {pkg.name}",
                        "tax_code": self.settings.stripe_tax_code,
                        "description": (pkg.summary or pkg.label or pkg.name)[:200],
                    },
                },
            }],
            "metadata": {"app": "examutor", "order_id": str(order.id),
                         "start_now_terms": START_NOW_TERMS},
            "payment_intent_data": {"metadata": {"app": "examutor", "order_id": str(order.id)}},
            "success_url": f"{base}/app/packages?paid=1",
            "cancel_url": f"{base}/packages?cancelled=1",
        }
        if self.settings.stripe_automatic_tax:
            params["automatic_tax"] = {"enabled": True}
        try:
            session = self.stripe.create_checkout_session(params, f"order-{order.id}")  # type: ignore[union-attr]
        except StripeError as exc:
            log.error("checkout failed for order %s: %s", order.id, exc)
            raise PaymentsUnavailable from exc
        order.stripe_session_id = session["id"]
        order.stripe_url = str(session["url"])[:1000]
        audit.record(self.db, user.id, "billing.checkout_started", "student_profile",
                     str(profile.id), {"package": pkg.id, "amount_cents": amount,
                                       "discount": kind, "discount_cents": discount,
                                       "start_now_terms": START_NOW_TERMS})
        return {"url": session["url"], "order_id": str(order.id), "price_cents": pkg.price_cents,
                "discount_cents": discount, "discount_kind": kind, "amount_cents": amount}

    def _reusable_order(self, user: User, profile: StudentProfile, pkg: Package, amount: int,
                        voucher: Voucher | None, kind: str | None) -> Order | None:
        """The same buyer asking again for the same thing within a few minutes gets the order they
        already have, not a second Stripe session."""
        since = bs.now() - REUSE_WINDOW
        return self.db.scalar(select(Order).where(
            Order.user_id == user.id, Order.student_profile_id == profile.id,
            Order.package_id == pkg.id, Order.status == "pending",
            Order.amount_cents == amount, Order.created_at >= since,
            Order.stripe_url.is_not(None),
            Order.voucher_id.is_(None) if voucher is None else Order.voucher_id == voucher.id,
            Order.discount_kind.is_(None) if kind is None else Order.discount_kind == kind,
        ).order_by(Order.created_at.desc()).limit(1))

    def _reserve_use(self, voucher: Voucher, student_id: UUID) -> None:
        """A code with a use limit counts the orders that are waiting at Stripe, so three people
        paying at once cannot all get a one-use code."""
        if not voucher.max_uses:
            return
        self.db.execute(select(Voucher.id).where(Voucher.id == voucher.id).with_for_update())
        self.db.refresh(voucher)
        waiting = self.db.scalar(select(func.count()).select_from(Order).where(
            Order.voucher_id == voucher.id, Order.status == "pending",
            Order.student_profile_id != student_id,
            Order.created_at >= bs.now() - REUSE_WINDOW)) or 0
        if voucher.uses + waiting >= voucher.max_uses:
            raise BadRequest("That code has been used as many times as it allows.")

    def _siblings_discount(self, profile: StudentProfile, pkg: Package) -> int:
        pct = siblings.percent(self.db)
        if pct <= 0 or not siblings.covers(pkg):
            return 0
        family = self.identity.family_profile_ids(profile)
        if not siblings.qualifies(self.db, profile.id, family):
            return 0
        return siblings.discount_cents(pkg, pct)

    # ------------------------------------------------------------------- webhook
    def handle_event(self, event: dict[str, Any]) -> str:
        """Apply one verified Stripe event. Returns a short word for the log."""
        event_id = str(event.get("id", ""))
        kind = str(event.get("type", ""))
        if not event_id:
            return "ignored"
        claim = self.db.begin_nested()
        self.db.add(StripeEvent(id=event_id, type=kind[:80]))
        try:
            self.db.flush()
        except IntegrityError:
            claim.rollback()
            return "duplicate"  # already handled; Stripe re-delivers until it gets a 200
        claim.commit()
        obj = (event.get("data") or {}).get("object") or {}
        if kind in ("checkout.session.completed", "checkout.session.async_payment_succeeded"):
            return self._paid(obj)
        if kind in ("checkout.session.expired", "checkout.session.async_payment_failed"):
            return self._not_paid(obj, "expired" if kind.endswith("expired") else "failed")
        if kind == "charge.refunded":
            return self._reverse(obj, "refunded", full_only=True)
        if kind == "charge.dispute.created":
            return self._reverse(obj, "disputed", full_only=False)
        if kind == "charge.dispute.closed":
            return self._dispute_closed(obj)
        return "ignored"

    def _order_for_session(self, obj: dict[str, Any]) -> Order | None:
        meta = obj.get("metadata") or {}
        if meta.get("app") != "examutor":
            return None  # another product sharing this Stripe account (for example Maiz Agents)
        return self.db.scalar(select(Order).where(
            Order.stripe_session_id == obj.get("id")).with_for_update())

    def _paid(self, obj: dict[str, Any]) -> str:
        order = self._order_for_session(obj)
        if order is None:
            return "ignored"
        if order.status in ("paid", "paid_unfulfilled"):
            return "already_paid"
        if obj.get("payment_status") not in ("paid", "no_payment_required"):
            return "waiting"  # a slow payment method; Stripe sends async_payment_succeeded later
        pi = obj.get("payment_intent")
        order.stripe_payment_intent = pi if isinstance(pi, str) else None
        if not self._matches_order(obj, order):
            log.error("amount mismatch on order %s: got subtotal %s %s", order.id,
                      obj.get("amount_subtotal"), obj.get("currency"))
            audit.record(self.db, order.user_id, "billing.payment_mismatch", "order",
                         str(order.id), {"expected": order.amount_cents})
            return self._needs_attention(
                order, "The amount or currency Stripe took did not match the order.", "mismatch")
        pkg = self.db.get(Package, order.package_id)
        if pkg is None:
            return self._needs_attention(order, "The package was removed.", "no_package")
        if order.student_profile_id is None:
            return self._needs_attention(order, "The student was deleted before the payment.",
                                         "no_student")
        if self._duplicate_payment(order):
            return self._needs_attention(
                order, "A second payment for the same package arrived within minutes of the "
                "first. Refund one of them.", "duplicate")
        redemption_id = self._use_code(order)
        grant = self.billing._grant(order.student_profile_id, pkg, "payment",
                                    redemption_id=redemption_id)
        grant.paid_cents = order.amount_cents
        order.status = "paid"
        order.paid_at = bs.now()
        order.grant_id = grant.id
        audit.record(self.db, order.user_id, "billing.payment_received", "student_profile",
                     str(order.student_profile_id),
                     {"package": order.package_id, "amount_cents": order.amount_cents})
        buyer = self.db.get(User, order.user_id)
        if buyer is not None:
            notify.send(self.mailer, self.settings, buyer.email, "purchase_receipt", name="",
                        plan=order.package_name, amount=notify.usd(order.amount_cents),
                        order_ref=order_ref(order), paid_on=notify.day(order.paid_at),
                        ends=notify.day(grant.ends_at))
        return "paid"

    def _duplicate_payment(self, order: Order) -> bool:
        return self.db.scalar(select(Order.id).where(
            Order.id != order.id, Order.student_profile_id == order.student_profile_id,
            Order.package_id == order.package_id, Order.status == "paid",
            Order.paid_at >= bs.now() - DUPLICATE_WINDOW)) is not None

    def _needs_attention(self, order: Order, reason: str, word: str) -> str:
        """Stripe took the money and we did not give the package: keep the order where the owner
        sees it in Admin, say so in the log and by email, and never lose track of it."""
        order.status = "paid_unfulfilled"
        order.note = reason[:200]
        order.paid_at = bs.now()
        audit.record(self.db, order.user_id, "billing.payment_needs_attention", "order",
                     str(order.id), {"reason": word})
        log.error("order %s needs attention: %s", order.id, word)
        notify.tell_owner(self.db, self.mailer, self.settings, order_ref=order_ref(order),
                          amount_cents=order.amount_cents, reason=reason)
        return word

    @staticmethod
    def _matches_order(obj: dict[str, Any], order: Order) -> bool:
        """Did Stripe sell what we asked for? Compare the price before tax and discounts, in the
        currency we created the session in. With Managed Payments the customer may pay in their own
        currency and with tax added, so the total and currency can differ; Stripe then reports the
        original amount in `currency_conversion`."""
        conv = obj.get("currency_conversion")
        if isinstance(conv, dict):
            return (conv.get("amount_subtotal") == order.amount_cents
                    and str(conv.get("source_currency", "")).lower() == order.currency)
        return (obj.get("amount_subtotal", obj.get("amount_total")) == order.amount_cents
                and str(obj.get("currency", "")).lower() == order.currency)

    def _use_code(self, order: Order) -> UUID | None:
        """Count the voucher and record the redemption. The student has paid, so this never
        blocks the grant: a code that ran out or was used meanwhile just goes unrecorded."""
        if order.voucher_id is None or order.student_profile_id is None:
            return None
        claim = self.db.begin_nested()
        try:
            counted = self.db.execute(
                update(Voucher).where(Voucher.id == order.voucher_id,
                                      (Voucher.max_uses == 0) | (Voucher.uses < Voucher.max_uses))
                .values(uses=Voucher.uses + 1))
            if counted.rowcount != 1:  # type: ignore[attr-defined]
                claim.rollback()  # ran out meanwhile: the buyer paid, so they still get access
                log.warning("voucher %s over its limit on order %s", order.voucher_id, order.id)
                return None
            red = Redemption(voucher_id=order.voucher_id, user_id=order.user_id,
                             student_profile_id=order.student_profile_id,
                             package_id=order.package_id, price_cents=order.price_cents,
                             discount_cents=order.discount_cents)
            self.db.add(red)
            self.db.flush()
        except IntegrityError:
            claim.rollback()
            return None
        claim.commit()
        return red.id

    def _not_paid(self, obj: dict[str, Any], status: str) -> str:
        order = self._order_for_session(obj)
        if order is None:
            return "ignored"
        if order.status == "pending":
            order.status = status
        return status

    def _reverse(self, obj: dict[str, Any], status: str, full_only: bool) -> str:
        """A refund or dispute takes the package back. A part refund keeps it (and is recorded)."""
        pi = obj.get("payment_intent")
        if not isinstance(pi, str):
            return "ignored"
        order = self.db.scalar(select(Order).where(
            Order.stripe_payment_intent == pi).with_for_update())
        if order is None or order.status not in ("paid", "refunded", "paid_unfulfilled"):
            return "ignored"
        refunded = int(obj.get("amount_refunded", 0) or 0)
        if full_only and refunded < obj.get("amount", order.amount_cents):
            order.refunded_cents = max(order.refunded_cents, refunded)
            order.note = f"Part refund of {notify.usd(refunded)}; access kept."
            audit.record(self.db, order.user_id, "billing.payment_part_refund", "order",
                         str(order.id), {"refunded_cents": refunded})
            return "partial_refund"
        was = order.status
        order.status = status
        order.ended_at = bs.now()
        if status == "refunded":
            order.refunded_cents = order.amount_cents
        if order.grant_id is not None:
            grant = self.db.get(Grant, order.grant_id)
            if grant is not None and grant.revoked_at is None:
                grant.revoked_at = bs.now()
        audit.record(self.db, order.user_id, f"billing.payment_{status}", "student_profile",
                     str(order.student_profile_id), {"package": order.package_id})
        if status == "refunded" and was != "refunded":
            buyer = self.db.get(User, order.user_id)
            if buyer is not None:
                notify.send(self.mailer, self.settings, buyer.email, "refund_issued", name="",
                            plan=order.package_name, amount=notify.usd(order.amount_cents),
                            order_ref=order_ref(order))
        return status

    def _dispute_closed(self, obj: dict[str, Any]) -> str:
        """A dispute we won gives the package back: the order is paid again and the grant is
        restored. A dispute we lost stays disputed."""
        if obj.get("status") != "won":
            return "ignored"
        pi = obj.get("payment_intent")
        if not isinstance(pi, str):
            return "ignored"
        order = self.db.scalar(select(Order).where(
            Order.stripe_payment_intent == pi).with_for_update())
        if order is None or order.status != "disputed":
            return "ignored"
        order.status = "paid"
        order.ended_at = None
        if order.grant_id is not None:
            grant = self.db.get(Grant, order.grant_id)
            if grant is not None:
                grant.revoked_at = None
        audit.record(self.db, order.user_id, "billing.dispute_won", "student_profile",
                     str(order.student_profile_id), {"package": order.package_id})
        return "dispute_won"

    # ------------------------------------------------------------------- reading
    def recent_orders(self, user: User, student_id: UUID) -> list[dict[str, Any]]:
        profile = self.identity.owned_profile(user, student_id)
        rows = self.db.scalars(select(Order).where(
            Order.student_profile_id == profile.id).order_by(Order.created_at.desc()).limit(20))
        return [{"id": str(o.id), "package": o.package_name, "status": o.status,
                 "amount_cents": o.amount_cents, "currency": o.currency,
                 "created_at": o.created_at.isoformat()} for o in rows]


    # ------------------------------------------------------------------- admin
    def admin_orders(self, user: User, status: str = "", q: str = "",
                     limit: int = 50, offset: int = 0) -> dict[str, Any]:
        """Every order, newest first, for the owner: the money, what each buyer has used (for the
        refund rule) and anything that needs a hand."""
        self.billing._admin(user)
        query = select(Order, User.email, StudentProfile.nickname).join(
            User, Order.user_id == User.id).outerjoin(
            StudentProfile, Order.student_profile_id == StudentProfile.id)
        if status:
            query = query.where(Order.status == status)
        if q.strip():
            like = "%" + bs.escape_like(q.strip()) + "%"
            query = query.where(User.email.ilike(like, escape="\\"))
        total = self.db.scalar(select(func.count()).select_from(query.subquery())) or 0
        rows = self.db.execute(query.order_by(Order.created_at.desc())
                               .limit(min(max(limit, 1), 100)).offset(max(offset, 0)))
        at = bs.now()
        out = []
        for o, email, nick in rows:
            grant = self.db.get(Grant, o.grant_id) if o.grant_id else None
            out.append({
                "id": str(o.id), "ref": order_ref(o), "email": email, "student": nick or "",
                "student_id": str(o.student_profile_id) if o.student_profile_id else None,
                "package": o.package_name, "status": o.status, "note": o.note or "",
                "price_cents": o.price_cents, "discount_cents": o.discount_cents,
                "amount_cents": o.amount_cents, "refunded_cents": o.refunded_cents,
                "currency": o.currency, "discount_kind": o.discount_kind,
                "created_at": o.created_at.isoformat(),
                "paid_at": o.paid_at.isoformat() if o.paid_at else None,
                "usage": usage.usage(self.db, grant, at),
                "can_fulfil": o.status == "paid_unfulfilled" and o.student_profile_id is not None
                and self.db.get(Package, o.package_id) is not None,
                "can_refund": o.status in ("paid", "paid_unfulfilled")
                and bool(o.stripe_payment_intent) and self.enabled,
            })
        return {"orders": out, "total": total, "limit": limit, "offset": offset}

    def admin_fulfil(self, user: User, order_id: UUID) -> dict[str, Any]:
        """Give the package for an order that was paid but not granted. Safe to repeat."""
        self.billing._admin(user)
        order = self.db.scalar(select(Order).where(Order.id == order_id).with_for_update())
        pkg = self.db.get(Package, order.package_id) if order else None
        if order is None or pkg is None or order.student_profile_id is None:
            raise bs.NotFound
        if order.status == "paid":
            return {"status": "paid", "grant_id": str(order.grant_id)}
        if order.status != "paid_unfulfilled":
            raise BadRequest("Only a paid order with no package can be fixed this way.")
        redemption_id = self._use_code(order)
        grant = self.billing._grant(order.student_profile_id, pkg, "payment",
                                    redemption_id=redemption_id, granted_by=user.id)
        grant.paid_cents = order.amount_cents
        order.status, order.note, order.grant_id = "paid", None, grant.id
        audit.record(self.db, user.id, "billing.order_fulfilled", "order", str(order.id),
                     {"package": order.package_id})
        buyer = self.db.get(User, order.user_id)
        if buyer is not None:
            notify.send(self.mailer, self.settings, buyer.email, "purchase_receipt", name="",
                        plan=order.package_name, amount=notify.usd(order.amount_cents),
                        order_ref=order_ref(order), paid_on=notify.day(order.paid_at),
                        ends=notify.day(grant.ends_at))
        return {"status": "paid", "grant_id": str(grant.id)}

    def admin_refund(self, user: User, order_id: UUID) -> dict[str, Any]:
        """Refund the whole payment through Stripe and take the package back. The owner decides
        (the usage figure is a guide, not a gate). Safe to repeat."""
        self.billing._admin(user)
        order = self.db.scalar(select(Order).where(Order.id == order_id).with_for_update())
        if order is None:
            raise bs.NotFound
        if order.status == "refunded":
            return {"status": "refunded"}
        if order.status not in ("paid", "paid_unfulfilled") or not order.stripe_payment_intent:
            raise BadRequest("This order cannot be refunded here.")
        if not self.enabled:
            raise PaymentsUnavailable
        try:
            self.stripe.create_refund(  # type: ignore[union-attr]
                order.stripe_payment_intent, f"refund-{order.id}")
        except StripeError as exc:
            log.error("refund failed for order %s: %s", order.id, exc)
            raise PaymentsUnavailable from exc
        self._reverse({"payment_intent": order.stripe_payment_intent,
                       "amount": order.amount_cents, "amount_refunded": order.amount_cents},
                      "refunded", full_only=True)
        audit.record(self.db, user.id, "billing.order_refunded_by_owner", "order", str(order.id),
                     {"amount_cents": order.amount_cents})
        return {"status": "refunded"}
