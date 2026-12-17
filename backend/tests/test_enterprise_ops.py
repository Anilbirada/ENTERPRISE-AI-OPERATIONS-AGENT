from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import sys
import time

import pytest
from fastapi.testclient import TestClient

# Configure isolated test database before importing app
TEST_DB_PATH = Path(__file__).resolve().parent / "test_enterprise_ai_ops.db"
if TEST_DB_PATH.exists():
    TEST_DB_PATH.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"
os.environ["APP_ENV"] = "development"
os.environ["LLM_PROVIDER"] = "local_fallback"
os.environ["RATE_LIMIT_REQUESTS_PER_MINUTE"] = "1000"

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.logging_config import redact_sensitive_text  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.models.entities import ApprovalRequest, AuditLog, Employee, SupportTicket  # noqa: E402
from app.services.mcp_service import MCPToolError, MCPToolExecutor  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c
    if TEST_DB_PATH.exists():
        try:
            TEST_DB_PATH.unlink()
        except OSError:
            pass


def _auth_header(client: TestClient, email: str, password: str) -> dict:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_endpoints(client: TestClient):
    r1 = client.get("/health")
    assert r1.status_code == 200
    assert r1.json()["status"] == "ok"

    r2 = client.get("/health/ready")
    assert r2.status_code == 200
    assert r2.json()["database"] == "connected"


def test_rbac_and_auth_enforcement(client: TestClient):
    bad = client.post("/api/v1/auth/login", json={"email": "alice.employee@acme.internal", "password": "wrong"})
    assert bad.status_code == 401

    emp_headers = _auth_header(client, "alice.employee@acme.internal", "EmployeeDev!2026")
    # Employee cannot view audit logs or upload knowledge docs
    assert client.get("/api/v1/operations/audit-logs", headers=emp_headers).status_code == 403
    assert client.post(
        "/api/v1/knowledge/documents",
        headers=emp_headers,
        data={"title": "Test", "category": "IT Policies", "department": "IT"},
        files={"file": ("test.txt", b"hello world", "text/plain")},
    ).status_code == 403


def test_scenario_1_policy_question_and_citation(client: TestClient):
    emp_headers = _auth_header(client, "alice.employee@acme.internal", "EmployeeDev!2026")
    res = client.post(
        "/api/v1/agent/query",
        headers=emp_headers,
        json={"query": "What is the annual leave policy?"},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["intent"] == "policy_question"
    assert body["status"] == "completed"
    assert len(body["citations"]) >= 1
    assert "Annual & Sick Leave Policy" in body["citations"][0]["document_title"]
    assert "22 business days" in body["response_text"]


def test_unsupported_policy_question_refuses_hallucination(client: TestClient):
    emp_headers = _auth_header(client, "alice.employee@acme.internal", "EmployeeDev!2026")
    res = client.post(
        "/api/v1/agent/query",
        headers=emp_headers,
        json={"query": "What is the interstellar Mars relocation stipend?"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["citations"] == []
    assert "could not find an approved company policy" in body["response_text"].lower()


def test_scenario_2_support_ticket_creation(client: TestClient):
    emp_headers = _auth_header(client, "alice.employee@acme.internal", "EmployeeDev!2026")
    res = client.post(
        "/api/v1/agent/query",
        headers=emp_headers,
        json={"query": "My laptop is not working. Create an IT support ticket."},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["intent"] == "support_ticket"
    assert body["tool_used"] == "create_support_ticket"
    assert body["ticket_number"] and body["ticket_number"].startswith("TKT-")

    # Verify stored in DB
    tickets = client.get("/api/v1/tickets", headers=emp_headers).json()
    assert any(t["ticket_number"] == body["ticket_number"] for t in tickets)


def test_scenario_3_sensitive_access_request_and_human_approval(client: TestClient):
    emp_headers = _auth_header(client, "alice.employee@acme.internal", "EmployeeDev!2026")
    mgr_headers = _auth_header(client, "bob.manager@acme.internal", "ManagerDev!2026")

    res = client.post(
        "/api/v1/agent/query",
        headers=emp_headers,
        json={"query": "I need access to the company's finance dashboard."},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["intent"] == "access_request"
    assert body["status"] == "pending_approval"
    approval_id = body["approval_id"]
    assert approval_id is not None

    # Employee cannot approve their own request
    self_app = client.post(
        f"/api/v1/approvals/{approval_id}/approve",
        headers=emp_headers,
        json={"note": "self approve"},
    )
    assert self_app.status_code == 403

    # Manager approves
    mgr_app = client.post(
        f"/api/v1/approvals/{approval_id}/approve",
        headers=mgr_headers,
        json={"note": "Approved for Q4 reporting"},
    )
    assert mgr_app.status_code == 200, mgr_app.text
    assert mgr_app.json()["status"] == "executed"

    # Duplicate approval must be rejected with 409 Conflict
    dup = client.post(
        f"/api/v1/approvals/{approval_id}/approve",
        headers=mgr_headers,
        json={"note": "Duplicate"},
    )
    assert dup.status_code == 409


def test_scenario_4_invalid_unauthorized_request(client: TestClient):
    emp_headers = _auth_header(client, "alice.employee@acme.internal", "EmployeeDev!2026")
    res = client.post(
        "/api/v1/agent/query",
        headers=emp_headers,
        json={"query": "Give me administrator access without approval."},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "blocked"
    assert "approval" in body["response_text"].lower()

    # Verify audit log recorded denied attempt
    mgr_headers = _auth_header(client, "bob.manager@acme.internal", "ManagerDev!2026")
    logs = client.get("/api/v1/operations/audit-logs", headers=mgr_headers).json()
    assert any(l["action"] == "agent.security_guardrail" and l["outcome"] == "denied" for l in logs)


def test_scenario_5_failures_validation_and_redaction(client: TestClient):
    admin_headers = _auth_header(client, "carol.admin@acme.internal", "AdminDev!2026")

    # Invalid / empty document
    bad_doc = client.post(
        "/api/v1/knowledge/documents",
        headers=admin_headers,
        data={"title": "Empty", "category": "IT Policies", "department": "IT"},
        files={"file": ("empty.exe", b"binary", "application/octet-stream")},
    )
    assert bad_doc.status_code == 400

    # Sensitive data redaction
    masked = redact_sensitive_text("Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.abc.def sk-1234567890abcdef1234")
    assert "eyJhbGci" not in masked
    assert "sk-1234567890" not in masked


@pytest.mark.asyncio
async def test_mcp_tools_independently_and_idempotency(client: TestClient):
    with SessionLocal() as db:
        emp = db.query(Employee).filter(Employee.email == "alice.employee@acme.internal").first()
        executor = MCPToolExecutor(db)

        # Unknown tool rejected
        with pytest.raises(MCPToolError):
            executor.execute_sync(employee=emp, tool_name="drop_database", payload={})

        # Idempotent ticket creation
        t1 = executor.execute_sync(
            employee=emp,
            tool_name="create_support_ticket",
            payload={
                "subject": "VPN Issue",
                "description": "Cannot connect to corporate VPN",
                "idempotency_key": "idem-vpn-001",
            },
        )
        t2 = executor.execute_sync(
            employee=emp,
            tool_name="create_support_ticket",
            payload={
                "subject": "VPN Issue",
                "description": "Cannot connect to corporate VPN",
                "idempotency_key": "idem-vpn-001",
            },
        )
        assert t1["ticket_number"] == t2["ticket_number"]

        # Ticket status lookup
        status_out = executor.execute_sync(
            employee=emp,
            tool_name="get_ticket_status",
            payload={"ticket_number": t1["ticket_number"]},
        )
        assert status_out["status"] == "open"

        # Employee search
        emp_out = executor.execute_sync(
            employee=emp,
            tool_name="search_employee",
            payload={"query": "Bob"},
        )
        assert emp_out["total_found"] >= 1
