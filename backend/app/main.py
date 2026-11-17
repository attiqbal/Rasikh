from fastapi import FastAPI

from app.api.privacy import router as privacy_router
from app.api.tutor import router as tutor_router
from app.config import get_settings
from app.modules.assessment.api import router as practice_router
from app.modules.assessment.exam_api import router as exam_router
from app.modules.assessment.exam_help_api import router as exam_help_router
from app.modules.billing.api import router as billing_router
from app.modules.billing.payments_api import router as payments_router
from app.modules.billing.payments_api import webhook_router as stripe_webhook_router
from app.modules.identity.api import router as identity_router
from app.modules.learn.api import router as learn_router
from app.modules.learn.deck_api import router as decks_router
from app.modules.learn.traps_api import router as traps_router
from app.modules.study_planner.api import router as study_plan_router

app = FastAPI(title="Examutor API", version="0.1.0", docs_url="/api/v1/docs",
              openapi_url="/api/v1/openapi.json")
app.include_router(identity_router)
app.include_router(practice_router)
app.include_router(exam_router)
app.include_router(exam_help_router)
app.include_router(learn_router)
app.include_router(traps_router)
app.include_router(decks_router)
app.include_router(tutor_router)
app.include_router(privacy_router)
app.include_router(study_plan_router)
app.include_router(billing_router)
app.include_router(payments_router)
app.include_router(stripe_webhook_router)


@app.get("/api/v1/health")
def health() -> dict[str, str]:
    """Liveness probe. Contains no secrets or environment values."""
    return {"status": "ok", "env": get_settings().env}
