"""Public, read-only pathway information (WS6): the certificate's tracks, published and sourced
university and scholarship entry bars, pathways and bridge routes. Confirmed rows only, for the
public /qa page. Pupil guidance needs WS3's directory and is served once screens land."""

from typing import Any

from fastapi import APIRouter

from app.modules.readiness.pathways import catalogue

router = APIRouter(prefix="/api/v1/readiness", tags=["readiness"])


@router.get("/pathways")
def pathways() -> dict[str, Any]:
    return catalogue().view(audience="public")
