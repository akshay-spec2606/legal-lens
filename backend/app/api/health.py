from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..core.config import settings
from ..core.database import get_db
from ..schemas import HealthOut
from ..services.clauses import gemini_ready
from ..services.ocr import available_ocr_backends

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", response_model=HealthOut)
def health_check(db: Session = Depends(get_db)) -> HealthOut:
    db_status = "ok"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"

    configured = gemini_ready()
    return HealthOut(
        status="ok" if db_status == "ok" else "degraded",
        database=db_status,
        jurisdiction="India",
        gemini_configured=configured,
        gemini_model=settings.gemini_model,
        ocr_backends=available_ocr_backends(),
        analysis_engine="gemini" if configured else "offline-heuristic",
        chat_engine="gemini" if configured else "offline-rag",
    )

