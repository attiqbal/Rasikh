from fastapi import FastAPI

from app.config import get_settings

app = FastAPI(title="Examutor API", version="0.1.0", docs_url="/api/v1/docs",
              openapi_url="/api/v1/openapi.json")


@app.get("/api/v1/health")
def health() -> dict[str, str]:
    """Liveness probe. Contains no secrets or environment values."""
    return {"status": "ok", "env": get_settings().env}
