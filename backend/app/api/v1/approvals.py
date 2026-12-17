from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import APPROVER_ROLES, enforce_rate_limit, get_current_employee, require_roles
from app.db.session import get_db
from app.models.entities import ApprovalRequest, Employee
from app.schemas.api_schemas import ApprovalDecision, ApprovalOut
from app.services.approval_service import process_approval_decision

router = APIRouter(prefix="/approvals", tags=["Human Approvals"], dependencies=[Depends(enforce_rate_limit)])


@router.get("", response_model=List[ApprovalOut])
def list_approvals(
    current_employee: Employee = Depends(get_current_employee),
    db: Session = Depends(get_db),
):
    q = db.query(ApprovalRequest).filter(ApprovalRequest.org_id == current_employee.org_id)
    if current_employee.role not in APPROVER_ROLES:
        q = q.filter(ApprovalRequest.requester_id == current_employee.id)
    return q.order_by(ApprovalRequest.created_at.desc()).limit(100).all()


@router.post("/{approval_id}/approve", response_model=ApprovalOut)
def approve_request(
    approval_id: str,
    payload: ApprovalDecision,
    reviewer: Employee = Depends(require_roles(APPROVER_ROLES)),
    db: Session = Depends(get_db),
):
    return process_approval_decision(
        db,
        approval_id=approval_id,
        reviewer=reviewer,
        decision="approve",
        note=payload.note,
    )


@router.post("/{approval_id}/reject", response_model=ApprovalOut)
def reject_request(
    approval_id: str,
    payload: ApprovalDecision,
    reviewer: Employee = Depends(require_roles(APPROVER_ROLES)),
    db: Session = Depends(get_db),
):
    return process_approval_decision(
        db,
        approval_id=approval_id,
        reviewer=reviewer,
        decision="reject",
        note=payload.note,
    )
