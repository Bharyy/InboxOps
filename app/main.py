from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import approvals, audit, emails, health, reports
from app.core.logging import setup_logging
from app.db.engine import create_tables


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    create_tables()
    yield


app = FastAPI(
    title="InboxOps",
    description="AI-powered email operations automation",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(health.router)
app.include_router(emails.router)
app.include_router(approvals.router)
app.include_router(reports.router)
app.include_router(audit.router)
