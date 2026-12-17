import asyncio
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import sys
import time
from typing import Any, Callable, Dict, List, Optional
import uuid

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import APPROVER_ROLES, ADMIN_ROLES
from app.models.entities import (
    AIRequest,
    ApprovalRequest,
    Employee,
    SupportTicket,
    ToolExecution,
)
from app.rag.retriever import search_knowledge_base
from app.services.audit_service import record_audit_log

# Ensure mcp_server schemas are importable
ROOT_DIR = Path(__file__).resolve().parent.parent.parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from mcp_server.schemas import (  # noqa: E402
    CreateSupportTicketInput,
    CreateSupportTicketOutput,
    GetRequestDetailsInput,
    GetRequestDetailsOutput,
    GetTicketStatusInput,
    GetTicketStatusOutput,
    SearchEmployeeInput,
    SearchEmployeeOutput,
    SearchPolicyInput,
    SearchPolicyOutput,
    SubmitAccessRequestInput,
    SubmitAccessRequestOutput,
)


class MCPToolDefinition:
    def __init__(
        self,
        tool_id: str,
        description: str,
        allowed_roles: set[str],
        input_model: Any,
        output_model: Any,
        requires_approval: bool = False,
        timeout_seconds: Optional[int] = None,
    ):
        self.tool_id = tool_id
        self.description = description
        self.allowed_roles = allowed_roles
        self.input_model = input_model
        self.output_model = output_model
        self.requires_approval = requires_approval
        self.timeout_seconds = timeout_seconds or get_settings().MCP_TOOL_TIMEOUT_SECONDS


ALL_ROLES = {"employee", "manager", "it_admin", "hr_admin", "super_admin"}

MCP_TOOL_REGISTRY: Dict[str, MCPToolDefinition] = {
    "search_policy": MCPToolDefinition(
        tool_id="search_policy",
        description="Search enterprise policy documents with semantic retrieval and metadata filters.",
        allowed_roles=ALL_ROLES,
        input_model=SearchPolicyInput,
        output_model=SearchPolicyOutput,
    ),
    "create_support_ticket": MCPToolDefinition(
        tool_id="create_support_ticket",
        description="Create an IT, HR, or Admin support ticket in PostgreSQL.",
        allowed_roles=ALL_ROLES,
        input_model=CreateSupportTicketInput,
        output_model=CreateSupportTicketOutput,
    ),
    "search_employee": MCPToolDefinition(
        tool_id="search_employee",
        description="Look up non-sensitive employee directory details within the same organization.",
        allowed_roles=ALL_ROLES,
        input_model=SearchEmployeeInput,
        output_model=SearchEmployeeOutput,
    ),
    "get_ticket_status": MCPToolDefinition(
        tool_id="get_ticket_status",
        description="Check current status of a support ticket by ticket number.",
        allowed_roles=ALL_ROLES,
        input_model=GetTicketStatusInput,
        output_model=GetTicketStatusOutput,
    ),
    "submit_access_request": MCPToolDefinition(
        tool_id="submit_access_request",
        description="Submit a sensitive access request that requires manager/admin human approval before execution.",
        allowed_roles=ALL_ROLES,
        input_model=SubmitAccessRequestInput,
        output_model=SubmitAccessRequestOutput,
        requires_approval=True,
    ),
    "get_request_details": MCPToolDefinition(
        tool_id="get_request_details",
        description="Retrieve status and metadata of an AI operations request.",
        allowed_roles=ALL_ROLES,
        input_model=GetRequestDetailsInput,
        output_model=GetRequestDetailsOutput,
    ),
}


class MCPToolError(Exception):
    """Structured MCP tool execution failure."""

    def __init__(self, message: str, status_code: str = "failed"):
        super().__init__(message)
        self.status_code = status_code


class MCPToolExecutor:
    """Executes registered MCP tools with strict validation, RBAC, timeout, idempotency, and audit logging."""

    def __init__(self, db: Session):
        self.db = db
        self.settings = get_settings()

    def list_tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "tool_id": t.tool_id,
                "description": t.description,
                "allowed_roles": sorted(t.allowed_roles),
                "requires_approval": t.requires_approval,
                "timeout_seconds": t.timeout_seconds,
                "input_schema": t.input_model.model_json_schema(),
                "output_schema": t.output_model.model_json_schema(),
            }
            for t in MCP_TOOL_REGISTRY.values()
        ]

    async def execute_async(
        self,
        *,
        employee: Employee,
        tool_name: str,
        payload: Dict[str, Any],
        ai_request_id: Optional[str] = None,
        trace_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        tool_def = MCP_TOOL_REGISTRY.get(tool_name)
        if not tool_def:
            raise MCPToolError(f"Unknown MCP tool: {tool_name}", status_code="denied")

        timeout = tool_def.timeout_seconds
        try:
            return await asyncio.wait_for(
                asyncio.to_thread(
                    self.execute_sync,
                    employee=employee,
                    tool_name=tool_name,
                    payload=payload,
                    ai_request_id=ai_request_id,
                    trace_id=trace_id,
                ),
                timeout=timeout,
            )
        except asyncio.TimeoutError as exc:
            self._log_execution(
                employee=employee,
                tool_name=tool_name,
                ai_request_id=ai_request_id,
                idempotency_key=payload.get("idempotency_key"),
                input_json=payload,
                output_json={},
                status="timeout",
                duration_ms=timeout * 1000,
                error_message=f"Tool '{tool_name}' exceeded {timeout}s timeout.",
            )
            raise MCPToolError(
                f"Tool '{tool_name}' timed out after {timeout} seconds.",
                status_code="timeout",
            ) from exc

    def execute_sync(
        self,
        *,
        employee: Employee,
        tool_name: str,
        payload: Dict[str, Any],
        ai_request_id: Optional[str] = None,
        trace_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        start = time.monotonic()
        tool_def = MCP_TOOL_REGISTRY.get(tool_name)
        if not tool_def:
            raise MCPToolError(f"Unknown MCP tool: {tool_name}", status_code="denied")

        # 1. Permission Check (independent of LLM)
        if employee.role not in tool_def.allowed_roles:
            self._log_execution(
                employee=employee,
                tool_name=tool_name,
                ai_request_id=ai_request_id,
                idempotency_key=payload.get("idempotency_key"),
                input_json=payload,
                output_json={},
                status="denied",
                duration_ms=int((time.monotonic() - start) * 1000),
                error_message="Permission denied for tool execution.",
            )
            raise MCPToolError("Permission denied for tool execution.", status_code="denied")

        # 2. Strict Pydantic Input Validation
        try:
            validated_input = tool_def.input_model(**payload)
        except ValidationError as exc:
            self._log_execution(
                employee=employee,
                tool_name=tool_name,
                ai_request_id=ai_request_id,
                idempotency_key=payload.get("idempotency_key"),
                input_json=payload,
                output_json={},
                status="failed",
                duration_ms=int((time.monotonic() - start) * 1000),
                error_message=f"Invalid tool input: {exc}",
            )
            raise MCPToolError(f"Invalid input for '{tool_name}': {exc}", status_code="failed") from exc

        # 3. Idempotency check
        idem_key = getattr(validated_input, "idempotency_key", None)
        if idem_key:
            existing = (
                self.db.query(ToolExecution)
                .filter(
                    ToolExecution.org_id == employee.org_id,
                    ToolExecution.tool_name == tool_name,
                    ToolExecution.idempotency_key == idem_key,
                    ToolExecution.status == "success",
                )
                .first()
            )
            if existing:
                return existing.output_json

        # 4. Dispatch handler
        handlers: Dict[str, Callable[[Employee, Any, Optional[str]], Dict[str, Any]]] = {
            "search_policy": self._handle_search_policy,
            "create_support_ticket": self._handle_create_ticket,
            "search_employee": self._handle_search_employee,
            "get_ticket_status": self._handle_get_ticket_status,
            "submit_access_request": self._handle_submit_access_request,
            "get_request_details": self._handle_get_request_details,
        }

        try:
            raw_output = handlers[tool_name](employee, validated_input, ai_request_id)
            validated_output = tool_def.output_model(**raw_output).model_dump()
            duration_ms = int((time.monotonic() - start) * 1000)

            self._log_execution(
                employee=employee,
                tool_name=tool_name,
                ai_request_id=ai_request_id,
                idempotency_key=idem_key,
                input_json=validated_input.model_dump(),
                output_json=validated_output,
                status="success",
                duration_ms=duration_ms,
                error_message=None,
            )
            record_audit_log(
                self.db,
                org_id=employee.org_id,
                actor_id=employee.id,
                actor_email=employee.email,
                action=f"mcp_tool.{tool_name}",
                resource_type="mcp_tool",
                resource_id=tool_name,
                outcome="success",
                details={"duration_ms": duration_ms},
                trace_id=trace_id,
            )
            return validated_output
        except MCPToolError:
            raise
        except Exception as exc:
            duration_ms = int((time.monotonic() - start) * 1000)
            self._log_execution(
                employee=employee,
                tool_name=tool_name,
                ai_request_id=ai_request_id,
                idempotency_key=idem_key,
                input_json=validated_input.model_dump(),
                output_json={},
                status="failed",
                duration_ms=duration_ms,
                error_message=str(exc),
            )
            raise MCPToolError(f"Tool '{tool_name}' failed: {exc}", status_code="failed") from exc

    def _log_execution(
        self,
        *,
        employee: Employee,
        tool_name: str,
        ai_request_id: Optional[str],
        idempotency_key: Optional[str],
        input_json: Dict[str, Any],
        output_json: Dict[str, Any],
        status: str,
        duration_ms: int,
        error_message: Optional[str],
    ) -> None:
        record = ToolExecution(
            org_id=employee.org_id,
            employee_id=employee.id,
            ai_request_id=ai_request_id,
            tool_name=tool_name,
            idempotency_key=idempotency_key,
            input_json=input_json,
            output_json=output_json,
            status=status,
            duration_ms=duration_ms,
            error_message=error_message,
        )
        self.db.add(record)
        self.db.commit()

    def _handle_search_policy(
        self, employee: Employee, data: SearchPolicyInput, _ai_req_id: Optional[str]
    ) -> Dict[str, Any]:
        matches = search_knowledge_base(
            self.db,
            org_id=employee.org_id,
            query=data.query,
            category=data.category,
            department=data.department,
            top_k=data.top_k,
        )
        return {"matches": matches, "total_found": len(matches)}

    def _handle_create_ticket(
        self, employee: Employee, data: CreateSupportTicketInput, _ai_req_id: Optional[str]
    ) -> Dict[str, Any]:
        ticket_num = f"TKT-{uuid.uuid4().hex[:8].upper()}"
        ticket = SupportTicket(
            org_id=employee.org_id,
            ticket_number=ticket_num,
            requester_id=employee.id,
            category=data.category,
            priority=data.priority,
            status="open",
            subject=data.subject,
            description=data.description,
            assigned_department=data.assigned_department,
        )
        self.db.add(ticket)
        self.db.commit()
        self.db.refresh(ticket)
        return {
            "ticket_id": ticket.id,
            "ticket_number": ticket.ticket_number,
            "status": ticket.status,
            "assigned_department": ticket.assigned_department,
        }

    def _handle_search_employee(
        self, employee: Employee, data: SearchEmployeeInput, _ai_req_id: Optional[str]
    ) -> Dict[str, Any]:
        q = self.db.query(Employee).filter(
            Employee.org_id == employee.org_id,
            Employee.is_active.is_(True),
        )
        if data.department:
            q = q.filter(Employee.department == data.department)
        term = f"%{data.query.lower()}%"
        rows = q.all()
        matched = [
            {
                "id": e.id,
                "employee_code": e.employee_code,
                "full_name": e.full_name,
                "email": e.email,
                "department": e.department,
                "title": e.title,
            }
            for e in rows
            if data.query.lower() in e.full_name.lower()
            or data.query.lower() in e.email.lower()
            or data.query.lower() in e.department.lower()
        ]
        return {"employees": matched[:10], "total_found": len(matched)}

    def _handle_get_ticket_status(
        self, employee: Employee, data: GetTicketStatusInput, _ai_req_id: Optional[str]
    ) -> Dict[str, Any]:
        ticket = (
            self.db.query(SupportTicket)
            .filter(
                SupportTicket.org_id == employee.org_id,
                SupportTicket.ticket_number == data.ticket_number,
            )
            .first()
        )
        if not ticket:
            raise MCPToolError(f"Ticket '{data.ticket_number}' not found.", status_code="failed")
        if ticket.requester_id != employee.id and employee.role not in (APPROVER_ROLES | ADMIN_ROLES):
            raise MCPToolError("Not authorized to view this ticket.", status_code="denied")
        return {
            "ticket_number": ticket.ticket_number,
            "subject": ticket.subject,
            "status": ticket.status,
            "priority": ticket.priority,
            "assigned_department": ticket.assigned_department,
        }

    def _handle_submit_access_request(
        self, employee: Employee, data: SubmitAccessRequestInput, ai_req_id: Optional[str]
    ) -> Dict[str, Any]:
        payload = {
            "requester_id": employee.id,
            "requester_email": employee.email,
            "resource_name": data.resource_name,
            "justification": data.justification,
        }
        payload_hash = hashlib.sha256(
            json.dumps(payload, sort_keys=True).encode("utf-8")
        ).hexdigest()
        idem_key = data.idempotency_key or f"acc-{uuid.uuid4().hex}"
        expires_at = datetime.now(timezone.utc) + timedelta(
            hours=self.settings.APPROVAL_EXPIRATION_HOURS
        )

        approval = ApprovalRequest(
            org_id=employee.org_id,
            requester_id=employee.id,
            ai_request_id=ai_req_id,
            operation_type="grant_system_access",
            resource_name=data.resource_name,
            justification=data.justification,
            payload_json=payload,
            payload_hash=payload_hash,
            idempotency_key=idem_key,
            status="pending",
            required_role=data.required_role,
            expires_at=expires_at,
        )
        self.db.add(approval)
        self.db.commit()
        self.db.refresh(approval)
        return {
            "approval_id": approval.id,
            "status": approval.status,
            "resource_name": approval.resource_name,
            "required_role": approval.required_role,
            "expires_at": approval.expires_at.isoformat(),
        }

    def _handle_get_request_details(
        self, employee: Employee, data: GetRequestDetailsInput, _ai_req_id: Optional[str]
    ) -> Dict[str, Any]:
        req = (
            self.db.query(AIRequest)
            .filter(AIRequest.org_id == employee.org_id, AIRequest.id == data.request_id)
            .first()
        )
        if not req:
            raise MCPToolError(f"Request '{data.request_id}' not found.", status_code="failed")
        if req.employee_id != employee.id and employee.role not in (APPROVER_ROLES | ADMIN_ROLES):
            raise MCPToolError("Not authorized to view this request.", status_code="denied")
        return {
            "request_id": req.id,
            "intent": req.intent,
            "department": req.department,
            "status": req.status,
            "tool_used": req.tool_used,
            "approval_id": req.approval_id,
        }
