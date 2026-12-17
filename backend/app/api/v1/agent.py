from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.agents.orchestrator import EnterpriseAgentOrchestrator
from app.core.security import enforce_rate_limit, get_current_employee
from app.db.session import get_db
from app.models.entities import AIRequest, Employee
from app.schemas.api_schemas import (
    AIRequestOut,
    AgentQueryRequest,
    AgentQueryResponse,
    CitationOut,
)

router = APIRouter(prefix="/agent", tags=["AI Operations Agent"], dependencies=[Depends(enforce_rate_limit)])


@router.post("/query", response_model=AgentQueryResponse)
def query_agent(
    payload: AgentQueryRequest,
    current_employee: Employee = Depends(get_current_employee),
    db: Session = Depends(get_db),
):
    orchestrator = EnterpriseAgentOrchestrator(db=db, employee=current_employee)
    req = orchestrator.run(query=payload.query, department_hint=payload.department_hint)

    citations = [
        CitationOut(
            document_id=c["document_id"],
            document_title=c["document_title"],
            category=c["category"],
            source_filename=c["source_filename"],
            score=c["score"],
            excerpt=c["excerpt"],
        )
        for c in (req.citations_json or [])
    ]

    ticket_number = None
    if req.tool_used == "create_support_ticket" and "**TKT-" in req.response_text:
        import re

        m = re.search(r"(TKT-[A-Z0-9]+)", req.response_text)
        if m:
            ticket_number = m.group(1)

    return AgentQueryResponse(
        request_id=req.id,
        trace_id=req.trace_id,
        intent=req.intent,
        department=req.department,
        status=req.status,
        response_text=req.response_text,
        citations=citations,
        tool_used=req.tool_used,
        ticket_number=ticket_number,
        approval_id=req.approval_id,
        latency_ms=req.latency_ms,
    )


@router.get("/history", response_model=List[AIRequestOut])
def get_request_history(
    current_employee: Employee = Depends(get_current_employee),
    db: Session = Depends(get_db),
):
    return (
        db.query(AIRequest)
        .filter(
            AIRequest.org_id == current_employee.org_id,
            AIRequest.employee_id == current_employee.id,
        )
        .order_by(AIRequest.created_at.desc())
        .limit(100)
        .all()
    )
