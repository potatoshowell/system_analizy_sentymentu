from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from api.dependencies import get_db

router = APIRouter(tags=["Health"])


@router.get("/health")
def health(request: Request, db: Session = Depends(get_db)):
    """Sprawdza, czy API może obsługiwać zapytania: baza odpowiada i model jest wczytany."""
    checks = {}

    try:
        db.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception:
        checks["database"] = "error"

    predictor = getattr(request.app.state, "predictor", None)
    checks["model"] = predictor.version if predictor else "error"

    healthy = "error" not in checks.values()
    return JSONResponse(
        status_code=200 if healthy else 503,
        content={"status": "ok" if healthy else "error", "checks": checks},
    )

