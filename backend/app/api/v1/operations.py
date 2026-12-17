from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import ADMIN_ROLES, APPROVER_ROLES, enforce_rate_limit, get_current_employee, require_roles
from app.db.session import get_db
from app.models.entities import AIRequest, ApprovalRequest, AuditLog, Employee, ToolExecution
from app.schemas.api_schemas import AuditLogOut, MonitoringSummary, ToolExecutionOut
from app.services.mcp_service import MCPToolExecutor

router = APIRouter(prefix="/operations", tags=["Operations, Tools & Monitoring"], dependencies=[Depends(enforce_rate_limit)])


@router.get("/tools")
def list_mcp_tools(
    current_employee: Employee = Depends(get_current_employee),
    db: Session = Depends(get_db),
):
    return {"tools": MCPToolExecutor(db).list_tools()}


@router.get("/tool-executions", response_model=List[ToolExecutionOut])
def list_tool_executions(
    staff: Employee = Depends(require_roles(APPROVER_ROLES | ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    return (
        db.query(ToolExecution)
        .filter(ToolExecution.org_id == staff.org_id)
        .order_by(ToolExecution.created_at.desc())
        .limit(100)
        .all()
    )


@router.get("/audit-logs", response_model=List[AuditLogOut])
def list_audit_logs(
    staff: Employee = Depends(require_roles(APPROVER_ROLES | ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    return (
        db.query(AuditLog)
        .filter(AuditLog.org_id == staff.org_id)
        .order_by(AuditLog.created_at.desc())
        .limit(200)
        .all()
    )


@router.get("/monitoring", response_model=MonitoringSummary)
def get_monitoring_summary(
    staff: Employee = Depends(require_roles(APPROVER_ROLES | ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    org_id = staff.org_id
    total_requests = db.query(AIRequest).filter(AIRequest.org_id == org_id).count()
    completed_requests = db.query(AIRequest).filter(AIRequest.org_id == org_id, AIRequest.status == "completed").count()
    pending_approvals = db.query(ApprovalRequest).filter(ApprovalRequest.org_id == org_id, ApprovalRequest.status == "pending").count()
    blocked_requests = db.query(AIRequest).filter(AIRequest.org_id == org_id, AIRequest.status == "blocked").count()
    failed_requests = db.query(AIRequest).filter(AIRequest.org_id == org_id, AIRequest.status == "failed").count()

    avg_latency = db.query(func.avg(AIRequest.latency_ms)).filter(AIRequest.org_id == org_id).scalar() or 0.0
    total_tokens = db.query(func.sum(AIRequest.token_usage)).filter(AIRequest.org_id == org_id).scalar() or 0
    tool_executions_count = db.query(ToolExecution).filter(ToolExecution.org_id == org_id).count()
    tool_failures_count = (
        db.query(ToolExecution)
        .filter(ToolExecution.org_id == org_id, ToolExecution.status.in_(["failed", "timeout", "denied"]))
        .count()
    )

    return MonitoringSummary(
        total_requests=total_requests,
        completed_requests=completed_requests,
        pending_approvals=pending_approvals,
        blocked_requests=blocked_requests,
        failed_requests=failed_requests,
        avg_latency_ms=round(float(avg_latency), 2),
        total_tokens=int(total_tokens),
        tool_executions_count=tool_executions_count,
        tool_failures_count=tool_failures_count,
        langfuse_enabled=get_settings().LANGFUSE_ENABLED,
    )
