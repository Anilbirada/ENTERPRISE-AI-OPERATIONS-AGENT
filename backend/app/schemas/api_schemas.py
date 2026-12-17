from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=4, max_length=128)


class EmployeeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    org_id: str
    employee_code: str
    email: EmailStr
    full_name: str
    department: str
    title: str
    role: str
    is_active: bool
    created_at: datetime


class EmployeeCreate(BaseModel):
    employee_code: str = Field(min_length=2, max_length=50)
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=200)
    department: str = Field(min_length=2, max_length=100)
    title: str = Field(default="Associate", max_length=150)
    role: str = Field(default="employee")
    password: str = Field(min_length=8, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    employee: EmployeeOut


class AgentQueryRequest(BaseModel):
    query: str = Field(min_length=2, max_length=4000)
    department_hint: Optional[str] = Field(default=None, max_length=100)


class CitationOut(BaseModel):
    document_id: str
    document_title: str
    category: str
    source_filename: str
    score: float
    excerpt: str


class AgentQueryResponse(BaseModel):
    request_id: str
    trace_id: str
    intent: str
    department: str
    status: str
    response_text: str
    citations: List[CitationOut] = Field(default_factory=list)
    tool_used: Optional[str] = None
    ticket_number: Optional[str] = None
    approval_id: Optional[str] = None
    latency_ms: int


class AIRequestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    employee_id: str
    query: str
    intent: str
    department: str
    status: str
    response_text: str
    citations_json: List[Dict[str, Any]]
    tool_used: Optional[str]
    approval_id: Optional[str]
    latency_ms: int
    token_usage: int
    trace_id: str
    error_message: Optional[str]
    created_at: datetime


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    category: str
    department: str
    source_filename: str
    file_type: str
    chunk_count: int
    is_active: bool
    created_at: datetime


class TicketCreate(BaseModel):
    subject: str = Field(min_length=3, max_length=255)
    description: str = Field(min_length=5, max_length=4000)
    category: str = Field(default="IT", max_length=100)
    priority: str = Field(default="medium", pattern="^(low|medium|high|critical)$")
    assigned_department: str = Field(default="IT", max_length=100)


class TicketUpdateStatus(BaseModel):
    status: str = Field(pattern="^(open|in_progress|resolved|closed)$")


class TicketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    ticket_number: str
    requester_id: str
    category: str
    priority: str
    status: str
    subject: str
    description: str
    assigned_department: str
    created_at: datetime
    updated_at: datetime


class ApprovalDecision(BaseModel):
    note: str = Field(default="", max_length=1000)


class ApprovalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    requester_id: str
    ai_request_id: Optional[str]
    operation_type: str
    resource_name: str
    justification: str
    payload_json: Dict[str, Any]
    status: str
    required_role: str
    reviewed_by: Optional[str]
    review_note: Optional[str]
    expires_at: datetime
    reviewed_at: Optional[datetime]
    executed_at: Optional[datetime]
    created_at: datetime


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    actor_id: Optional[str]
    actor_email: Optional[str]
    action: str
    resource_type: str
    resource_id: Optional[str]
    outcome: str
    details_json: Dict[str, Any]
    trace_id: Optional[str]
    created_at: datetime


class ToolExecutionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    employee_id: str
    tool_name: str
    status: str
    duration_ms: int
    error_message: Optional[str]
    created_at: datetime


class MonitoringSummary(BaseModel):
    total_requests: int
    completed_requests: int
    pending_approvals: int
    blocked_requests: int
    failed_requests: int
    avg_latency_ms: float
    total_tokens: int
    tool_executions_count: int
    tool_failures_count: int
    langfuse_enabled: bool
