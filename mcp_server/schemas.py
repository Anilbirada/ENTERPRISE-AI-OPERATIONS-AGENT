from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class SearchPolicyInput(BaseModel):
    query: str = Field(min_length=2, max_length=500)
    category: Optional[str] = Field(default=None, max_length=100)
    department: Optional[str] = Field(default=None, max_length=100)
    top_k: int = Field(default=5, ge=1, le=10)


class SearchPolicyOutput(BaseModel):
    matches: List[Dict[str, Any]]
    total_found: int


class CreateSupportTicketInput(BaseModel):
    subject: str = Field(min_length=3, max_length=255)
    description: str = Field(min_length=5, max_length=4000)
    category: str = Field(default="IT", max_length=100)
    priority: str = Field(default="medium", pattern="^(low|medium|high|critical)$")
    assigned_department: str = Field(default="IT", max_length=100)
    idempotency_key: Optional[str] = Field(default=None, max_length=100)


class CreateSupportTicketOutput(BaseModel):
    ticket_id: str
    ticket_number: str
    status: str
    assigned_department: str


class SearchEmployeeInput(BaseModel):
    query: str = Field(min_length=2, max_length=200)
    department: Optional[str] = Field(default=None, max_length=100)


class SearchEmployeeOutput(BaseModel):
    employees: List[Dict[str, Any]]
    total_found: int


class GetTicketStatusInput(BaseModel):
    ticket_number: str = Field(min_length=3, max_length=30)


class GetTicketStatusOutput(BaseModel):
    ticket_number: str
    subject: str
    status: str
    priority: str
    assigned_department: str


class SubmitAccessRequestInput(BaseModel):
    resource_name: str = Field(min_length=2, max_length=200)
    justification: str = Field(min_length=5, max_length=1000)
    required_role: str = Field(default="manager", max_length=50)
    idempotency_key: Optional[str] = Field(default=None, max_length=100)


class SubmitAccessRequestOutput(BaseModel):
    approval_id: str
    status: str
    resource_name: str
    required_role: str
    expires_at: str


class GetRequestDetailsInput(BaseModel):
    request_id: str = Field(min_length=4, max_length=64)


class GetRequestDetailsOutput(BaseModel):
    request_id: str
    intent: str
    department: str
    status: str
    tool_used: Optional[str]
    approval_id: Optional[str]
