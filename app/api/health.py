from fastapi import APIRouter, Depends
from sqlmodel import Session, text

from app.api.deps import get_db
from app.core.config import get_settings
from app.integrations.gmail import GmailAdapter
from app.integrations.notion import NotionAdapter

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check(session: Session = Depends(get_db)):
    settings = get_settings()
    db_ok = False
    try:
        session.exec(text("SELECT 1"))
        db_ok = True
    except Exception:
        pass

    gmail_ok = False
    notion_ok = False
    try:
        gmail_ok = GmailAdapter().health_check()
    except Exception:
        pass
    try:
        notion_ok = NotionAdapter().health_check()
    except Exception:
        pass

    ai_status = "ok" if settings.effective_llm_api_key else "no_key_fallback_only"

    return {
        "status": "healthy" if db_ok else "degraded",
        "env": settings.app_env,
        "services": {
            "database": "ok" if db_ok else "error",
            "ai": ai_status,
            "ai_provider": settings.llm_provider,
            "ai_model": settings.effective_llm_model,
            "gmail_mcp": "ok" if gmail_ok else "unavailable",
            "notion_mcp": "ok" if notion_ok else "unavailable",
        },
    }
