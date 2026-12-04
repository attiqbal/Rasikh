"""HTTP API of payments: start a Stripe checkout, and receive Stripe's signed webhook."""

import json
import logging
from functools import lru_cache
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import (
    Principal,
    check_origin,
    current_principal,
    get_db,
    get_identity,
    get_limiter,
    limit,
)
from app.config import Settings, get_settings
from app.core.ratelimit import RateLimiter
from app.modules.billing import payments as pay
from app.modules.billing import service as bs
from app.modules.billing.api import Slug
from app.modules.billing.payments import PaymentsService
from app.modules.billing.stripe_client import BadSignature, HttpStripe, StripeApi, verify_signature
from app.modules.identity import service as identity_service
from app.modules.identity.service import IdentityService

log = logging.getLogger("examutor.payments")

# Browser calls: signed-in, same-site only (check_origin), like the rest of billing.
router = APIRouter(prefix="/api/v1", tags=["payments"], dependencies=[Depends(check_origin)])
# Stripe's server calls: no browser origin and no session; the signature is the proof.
webhook_router = APIRouter(prefix="/api/v1/payments", tags=["payments"])

Me = Annotated[Principal, Depends(current_principal)]
MAX_WEBHOOK_BYTES = 256 * 1024  # Stripe events are a few KB


@lru_cache
def _stripe(key: str) -> StripeApi:
    return HttpStripe(key)


def get_stripe(settings: Annotated[Settings, Depends(get_settings)]) -> StripeApi | None:
    return _stripe(settings.stripe_secret_key) if settings.stripe_secret_key else None


def get_payments(db: Annotated[Session, Depends(get_db)],
                 identity: Annotated[IdentityService, Depends(get_identity)],
                 settings: Annotated[Settings, Depends(get_settings)],
                 stripe: Annotated[StripeApi | None, Depends(get_stripe)]) -> PaymentsService:
    return PaymentsService(db, identity, settings, stripe)


Payments = Annotated[PaymentsService, Depends(get_payments)]


class CheckoutIn(BaseModel):
    package_id: Slug
    code: Annotated[str, Field(max_length=40)] = ""
    # The buyer ticked "start my access now" (and the refund wording) on the checkout form.
    # Needed for any order that goes to Stripe; a code that covers the whole price needs none.
    start_now: bool = False


@router.get("/payments/status")
def payments_status(payments: Payments) -> dict[str, bool]:
    """Whether the Buy buttons should be shown."""
    return {"enabled": payments.enabled}


@router.post("/students/{student_id}/checkout")
def checkout(student_id: UUID, body: CheckoutIn, request: Request, who: Me, payments: Payments,
             limiter: Annotated[RateLimiter, Depends(get_limiter)]) -> dict[str, Any]:
    limit(request, limiter, "checkout", str(who.user.id), 20, 3600)
    try:
        return payments.checkout(who.user, student_id, body.package_id, body.code, body.start_now)
    except pay.PaymentsUnavailable as exc:
        raise HTTPException(
            503, "Payments are not available right now. Please try again soon.") from exc
    except (identity_service.NotFound, bs.NotFound) as exc:
        raise HTTPException(404, "Not found") from exc
    except bs.BadRequest as exc:
        raise HTTPException(409, str(exc)) from exc


@router.get("/students/{student_id}/orders")
def orders(student_id: UUID, who: Me, payments: Payments) -> dict[str, Any]:
    try:
        return {"orders": payments.recent_orders(who.user, student_id)}
    except identity_service.NotFound as exc:
        raise HTTPException(404, "Not found") from exc


@router.get("/admin/orders")
def admin_orders(who: Me, payments: Payments,
                 status: Annotated[str, Query(max_length=16)] = "",
                 q: Annotated[str, Query(max_length=100)] = "",
                 limit: Annotated[int, Query(ge=1, le=100)] = 50,
                 offset: Annotated[int, Query(ge=0, le=100_000)] = 0) -> dict[str, Any]:
    try:
        return payments.admin_orders(who.user, status, q, limit, offset)
    except bs.Forbidden as exc:
        raise HTTPException(403, "Admin only") from exc


@router.post("/admin/orders/{order_id}/fulfil")
def admin_fulfil(order_id: UUID, who: Me, payments: Payments) -> dict[str, Any]:
    """Give the package for an order that was paid but not granted. Safe to repeat."""
    try:
        return payments.admin_fulfil(who.user, order_id)
    except bs.Forbidden as exc:
        raise HTTPException(403, "Admin only") from exc
    except bs.NotFound as exc:
        raise HTTPException(404, "Not found") from exc
    except bs.BadRequest as exc:
        raise HTTPException(409, str(exc)) from exc


@router.post("/admin/orders/{order_id}/refund")
def admin_refund(order_id: UUID, who: Me, payments: Payments,
                 idempotency_key: Annotated[str, Header(min_length=8, max_length=128)]
                 ) -> dict[str, Any]:
    """Refund the whole payment and take the package back. The Idempotency-Key is required;
    repeating the call refunds once."""
    try:
        return payments.admin_refund(who.user, order_id)
    except bs.Forbidden as exc:
        raise HTTPException(403, "Admin only") from exc
    except bs.NotFound as exc:
        raise HTTPException(404, "Not found") from exc
    except bs.BadRequest as exc:
        raise HTTPException(409, str(exc)) from exc
    except pay.PaymentsUnavailable as exc:
        raise HTTPException(503, "Stripe could not be reached. Try again soon.") from exc


@webhook_router.post("/stripe/webhook")
async def stripe_webhook(request: Request, payments: Payments,
                         settings: Annotated[Settings, Depends(get_settings)]) -> dict[str, str]:
    if int(request.headers.get("content-length") or 0) > MAX_WEBHOOK_BYTES:
        raise HTTPException(413, "Too large")
    body = await request.body()
    if len(body) > MAX_WEBHOOK_BYTES:
        raise HTTPException(413, "Too large")
    if not settings.stripe_webhook_secret:
        raise HTTPException(503, "Webhook not configured")
    try:
        verify_signature(body, request.headers.get("stripe-signature", ""),
                         settings.stripe_webhook_secret)
        event = json.loads(body)
    except (BadSignature, ValueError) as exc:
        raise HTTPException(400, "Bad signature") from exc
    result = payments.handle_event(event)
    log.info("stripe event %s %s -> %s", event.get("id"), event.get("type"), result)
    return {"received": result}

