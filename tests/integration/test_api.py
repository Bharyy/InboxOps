"""
Integration tests for the FastAPI endpoints.
"""

from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from app.api.deps import get_db
from app.main import app
from app.models.all_models import *  # noqa: F401, F403


@pytest.fixture(name="client")
def fixture_client():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)

    def override_get_db():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    # Prevent lifespan from creating tables on the module-level engine
    with patch("app.main.create_tables"), patch("app.main.setup_logging"):
        client = TestClient(app)
        yield client

    app.dependency_overrides.clear()
    SQLModel.metadata.drop_all(engine)


class TestEmailEndpoints:
    def test_ingest_email(self, client):
        resp = client.post("/emails/ingest", json={
            "message_id": "api-test-001",
            "sender": "test@example.com",
            "subject": "API Test Email",
            "body_text": "Hello from the test.",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["message_id"] == "api-test-001"
        assert data["status"] == "pending"

    def test_ingest_duplicate_is_idempotent(self, client):
        payload = {
            "message_id": "api-dup-001",
            "sender": "test@example.com",
            "subject": "Dup",
        }
        resp1 = client.post("/emails/ingest", json=payload)
        resp2 = client.post("/emails/ingest", json=payload)
        assert resp1.json()["id"] == resp2.json()["id"]

    def test_list_emails(self, client):
        client.post("/emails/ingest", json={
            "message_id": "list-001", "sender": "a@b.com", "subject": "One",
        })
        client.post("/emails/ingest", json={
            "message_id": "list-002", "sender": "c@d.com", "subject": "Two",
        })
        resp = client.get("/emails/")
        assert resp.status_code == 200
        assert len(resp.json()) == 2

    def test_get_email_not_found(self, client):
        resp = client.get("/emails/999")
        assert resp.status_code == 404


class TestHealthEndpoint:
    def test_health_check(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] in ("healthy", "degraded")
        assert "services" in data


class TestApprovalEndpoints:
    def test_pending_approvals_empty(self, client):
        resp = client.get("/approvals/pending")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_approve_nonexistent_action(self, client):
        resp = client.post("/approvals/999", json={"approved": True, "approved_by": "test"})
        assert resp.status_code == 404
