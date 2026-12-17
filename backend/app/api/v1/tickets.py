from typing import List
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import ADMIN_ROLES, APPROVER_ROLES, enforce_rate_limit, get_current_employee, require_roles
from app.db.session import get_db
from app.models.entities import Employee, SupportTicket
from app.schemas.api_schemas import TicketCreate, TicketOut, TicketUpdateStatus
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/tickets", tags=["Support Tickets"], dependencies=[Depends(enforce_rate_limit)])


@router.get("", response_model=List[TicketOut])
def list_tickets(
    current_employee: Employee = Depends(get_current_employee),
    db: Session = Depends(get_db),
):
    q = db.query(SupportTicket).filter(SupportTicket.org_id == current_employee.org_id)
    if current_employee.role not in (APPROVER_ROLES | ADMIN_ROLES):
        q = q.filter(SupportTicket.requester_id == current_employee.id)
    return q.order_by(SupportTicket.created_at.desc()).limit(100).all()


@router.post("", response_model=TicketOut, status_code=status.HTTP_201_CREATED)
def create_ticket(
    payload: TicketCreate,
    current_employee: Employee = Depends(get_current_employee),
    db: Session = Depends(get_db),
):
    ticket = SupportTicket(
        org_id=current_employee.org_id,
        ticket_number=f"TKT-{uuid.uuid4().hex[:8].upper()}",
        requester_id=current_employee.id,
        category=payload.category,
        priority=payload.priority,
        status="open",
        subject=payload.subject,
        description=payload.description,
        assigned_department=payload.assigned_department,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)

    record_audit_log(
        db,
        org_id=current_employee.org_id,
        actor_id=current_employee.id,
        actor_email=current_employee.email,
        action="ticket.create",
        resource_type="support_ticket",
        resource_id=ticket.id,
        outcome="success",
        details={"ticket_number": ticket.ticket_number},
    )
    return ticket


@router.patch("/{ticket_id}/status", response_model=TicketOut)
def update_ticket_status(
    ticket_id: str,
    payload: TicketUpdateStatus,
    staff: Employee = Depends(require_roles(APPROVER_ROLES | ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    ticket = (
        db.query(SupportTicket)
        .filter(SupportTicket.id == ticket_id, SupportTicket.org_id == staff.org_id)
        .first()
    )
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found.")
    ticket.status = payload.status
    db.commit()
    db.refresh(ticket)
    record_audit_log(
        db,
        org_id=staff.org_id,
        actor_id=staff.id,
        actor_email=staff.email,
        action="ticket.update_status",
        resource_type="support_ticket",
        resource_id=ticket.id,
        outcome="success",
        details={"status": ticket.status},
    )
    return ticket
