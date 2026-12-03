"""Paying for a package with Stripe Checkout.

The server decides everything (invariant 1): which package, the price, what a voucher code takes
off, and who may buy. The browser only receives a Stripe URL. A package is granted only when
Stripe's signed webhook says the money arrived and the amount matches the order, never because a
browser came back to the success page. Every webhook step is safe to repeat.
"""

import logging
from typing import Any
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import Settings
from app.modules.admin_audit import service as audit
from app.modules.billing import service as bs
from app.modules.billing import siblings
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
        audit.record(self.db, user.id, "billing.checkout_started", "student_profile",
                     str(profile.id), {"package": pkg.id, "amount_cents": amount,
                                       "discount": kind, "discount_cents": discount,
                                       "start_now_terms": START_NOW_TERMS})
        return {"url": session["url"], "order_id": str(order.id), "price_cents": pkg.price_cents,
                "discount_cents": discount, "discount_kind": kind, "amount_cents": amount}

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
        if order.status == "paid":
            return "already_paid"
        if obj.get("payment_status") not in ("paid", "no_payment_required"):
            return "waiting"  # a slow payment method; Stripe sends async_payment_succeeded later
        if not self._matches_order(obj, order):
            order.status = "failed"
            log.error("amount mismatch on order %s: got subtotal %s %s", order.id,
                      obj.get("amount_subtotal"), obj.get("currency"))
            audit.record(self.db, order.user_id, "billing.payment_mismatch", "order",
                         str(order.id), {"expected": order.amount_cents})
            return "mismatch"
        pkg = self.db.get(Package, order.package_id)
        if pkg is None or order.student_profile_id is None:
            order.status = "failed"
            return "no_package"
        redemption_id = self._use_code(order)
        grant = self.billing._grant(order.student_profile_id, pkg, "payment",
                                    redemption_id=redemption_id)
        grant.paid_cents = order.amount_cents
        order.status = "paid"
        order.paid_at = bs.now()
        order.grant_id = grant.id
        pi = obj.get("payment_intent")
        order.stripe_payment_intent = pi if isinstance(pi, str) else None
        audit.record(self.db, order.user_id, "billing.payment_received", "student_profile",
                     str(order.student_profile_id),
                     {"package": order.package_id, "amount_cents": order.amount_cents})
        return "paid"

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
            self.db.execute(update(Voucher).where(Voucher.id == order.voucher_id)
                            .values(uses=Voucher.uses + 1))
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
        """A refund or dispute takes the package back. A part refund keeps it."""
        pi = obj.get("payment_intent")
        if not isinstance(pi, str):
            return "ignored"
        order = self.db.scalar(select(Order).where(
            Order.stripe_payment_intent == pi).with_for_update())
        if order is None or order.status not in ("paid", "refunded"):
            return "ignored"
        if full_only and obj.get("amount_refunded", 0) < obj.get("amount", order.amount_cents):
            return "partial_refund"
        order.status = status
        order.ended_at = bs.now()
        if order.grant_id is not None:
            grant = self.db.get(Grant, order.grant_id)
            if grant is not None and grant.revoked_at is None:
                grant.revoked_at = bs.now()
        audit.record(self.db, order.user_id, f"billing.payment_{status}", "student_profile",
                     str(order.student_profile_id), {"package": order.package_id})
        return status

    # ------------------------------------------------------------------- reading
    def recent_orders(self, user: User, student_id: UUID) -> list[dict[str, Any]]:
        profile = self.identity.owned_profile(user, student_id)
        rows = self.db.scalars(select(Order).where(
            Order.student_profile_id == profile.id).order_by(Order.created_at.desc()).limit(20))
        return [{"id": str(o.id), "package": o.package_name, "status": o.status,
                 "amount_cents": o.amount_cents, "currency": o.currency,
                 "created_at": o.created_at.isoformat()} for o in rows]

