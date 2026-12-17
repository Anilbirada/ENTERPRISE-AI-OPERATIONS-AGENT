from datetime import datetime, timezone
import hashlib
import json
import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import APPROVER_ROLES
from app.models.entities import ApprovalRequest, Employee, SupportTicket
from app.services.audit_service import record_audit_log


def _verify_payload_hash(approval: ApprovalRequest) -> bool:
    computed = hashlib.sha256(
        json.dumps(approval.payload_json, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return computed == approval.payload_hash


def process_approval_decision(
    db: Session,
    *,
    approval_id: str,
    reviewer: Employee,
    decision: str,
    note: str = "",
) -> ApprovalRequest:
    if reviewer.role not in APPROVER_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only managers or administrators can approve or reject requests.",
        )

    approval = (
        db.query(ApprovalRequest)
        .filter(
            ApprovalRequest.id == approval_id,
            ApprovalRequest.org_id == reviewer.org_id,
        )
        .first()
    )
    if not approval:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Approval request not found.")

    if approval.requester_id == reviewer.id and reviewer.role != "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Requesters cannot approve their own access requests.",
        )

    if approval.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Approval request has already been processed (status={approval.status}).",
        )

    now = datetime.now(timezone.utc)
    expires_at = approval.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at < now:
        approval.status = "expired"
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Approval request has expired and can no longer be executed.",
        )

    if not _verify_payload_hash(approval):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Approval payload integrity check failed.",
        )

    approval.reviewed_by = reviewer.id
    approval.review_note = note
    approval.reviewed_at = now

    if decision == "reject":
        approval.status = "rejected"
        db.commit()
        db.refresh(approval)
        record_audit_log(
            db,
            org_id=reviewer.org_id,
            actor_id=reviewer.id,
            actor_email=reviewer.email,
            action="approval.rejected",
            resource_type="approval_request",
            resource_id=approval.id,
            outcome="success",
            details={"resource_name": approval.resource_name, "note": note},
        )
        return approval

    if decision == "approve":
        # Execute the authorized provisioning action atomically
        ticket = SupportTicket(
            org_id=approval.org_id,
            ticket_number=f"PRV-{uuid.uuid4().hex[:8].upper()}",
            requester_id=approval.requester_id,
            category="Access Provisioning",
            priority="high",
            status="resolved",
            subject=f"Approved Access: {approval.resource_name}",
            description=f"Approved by {reviewer.email}. Justification: {approval.justification}",
            assigned_department="IT",
        )
        db.add(ticket)
        approval.status = "executed"
        approval.executed_at = now
        db.commit()
        db.refresh(approval)

        record_audit_log(
            db,
            org_id=reviewer.org_id,
            actor_id=reviewer.id,
            actor_email=reviewer.email,
            action="approval.approved_and_executed",
            resource_type="approval_request",
            resource_id=approval.id,
            outcome="success",
            details={
                "resource_name": approval.resource_name,
                "provisioning_ticket": ticket.ticket_number,
            },
        )
        return approval

    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid decision.")
