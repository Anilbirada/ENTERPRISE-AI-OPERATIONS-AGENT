"""Standalone MCP Server exposing Enterprise AI Operations tools via FastMCP."""

import os
import sys
from pathlib import Path
from typing import Optional

from mcp.server.fastmcp import FastMCP

# Ensure backend package is importable when running standalone
ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

mcp = FastMCP("enterprise-ai-ops-mcp")


@mcp.tool(
    name="search_policy",
    description="Search enterprise policy documents (HR, IT, Finance, Admin, Security, SOPs) using semantic retrieval.",
)
def search_policy_tool(
    org_id: str,
    employee_id: str,
    query: str,
    category: Optional[str] = None,
    department: Optional[str] = None,
    top_k: int = 5,
) -> dict:
    from app.db.session import SessionLocal
    from app.models.entities import Employee
    from app.services.mcp_service import MCPToolExecutor

    with SessionLocal() as db:
        emp = db.query(Employee).filter(Employee.id == employee_id, Employee.org_id == org_id).first()
        if not emp:
            return {"error": "Unauthorized employee context."}
        return MCPToolExecutor(db).execute_sync(
            employee=emp,
            tool_name="search_policy",
            payload={"query": query, "category": category, "department": department, "top_k": top_k},
        )


@mcp.tool(
    name="create_support_ticket",
    description="Create an IT, HR, or Admin support ticket in PostgreSQL with idempotency support.",
)
def create_support_ticket_tool(
    org_id: str,
    employee_id: str,
    subject: str,
    description: str,
    category: str = "IT",
    priority: str = "medium",
    assigned_department: str = "IT",
    idempotency_key: Optional[str] = None,
) -> dict:
    from app.db.session import SessionLocal
    from app.models.entities import Employee
    from app.services.mcp_service import MCPToolExecutor

    with SessionLocal() as db:
        emp = db.query(Employee).filter(Employee.id == employee_id, Employee.org_id == org_id).first()
        if not emp:
            return {"error": "Unauthorized employee context."}
        return MCPToolExecutor(db).execute_sync(
            employee=emp,
            tool_name="create_support_ticket",
            payload={
                "subject": subject,
                "description": description,
                "category": category,
                "priority": priority,
                "assigned_department": assigned_department,
                "idempotency_key": idempotency_key,
            },
        )


@mcp.tool(
    name="search_employee",
    description="Look up basic directory information (name, department, title) for active employees.",
)
def search_employee_tool(
    org_id: str,
    employee_id: str,
    query: str,
    department: Optional[str] = None,
) -> dict:
    from app.db.session import SessionLocal
    from app.models.entities import Employee
    from app.services.mcp_service import MCPToolExecutor

    with SessionLocal() as db:
        emp = db.query(Employee).filter(Employee.id == employee_id, Employee.org_id == org_id).first()
        if not emp:
            return {"error": "Unauthorized employee context."}
        return MCPToolExecutor(db).execute_sync(
            employee=emp,
            tool_name="search_employee",
            payload={"query": query, "department": department},
        )


@mcp.tool(
    name="get_ticket_status",
    description="Look up the current status of a support ticket by ticket number.",
)
def get_ticket_status_tool(org_id: str, employee_id: str, ticket_number: str) -> dict:
    from app.db.session import SessionLocal
    from app.models.entities import Employee
    from app.services.mcp_service import MCPToolExecutor

    with SessionLocal() as db:
        emp = db.query(Employee).filter(Employee.id == employee_id, Employee.org_id == org_id).first()
        if not emp:
            return {"error": "Unauthorized employee context."}
        return MCPToolExecutor(db).execute_sync(
            employee=emp,
            tool_name="get_ticket_status",
            payload={"ticket_number": ticket_number},
        )


@mcp.tool(
    name="submit_access_request",
    description="Submit a sensitive system or resource access request for mandatory human manager approval.",
)
def submit_access_request_tool(
    org_id: str,
    employee_id: str,
    resource_name: str,
    justification: str,
    required_role: str = "manager",
    idempotency_key: Optional[str] = None,
) -> dict:
    from app.db.session import SessionLocal
    from app.models.entities import Employee
    from app.services.mcp_service import MCPToolExecutor

    with SessionLocal() as db:
        emp = db.query(Employee).filter(Employee.id == employee_id, Employee.org_id == org_id).first()
        if not emp:
            return {"error": "Unauthorized employee context."}
        return MCPToolExecutor(db).execute_sync(
            employee=emp,
            tool_name="submit_access_request",
            payload={
                "resource_name": resource_name,
                "justification": justification,
                "required_role": required_role,
                "idempotency_key": idempotency_key,
            },
        )


@mcp.tool(
    name="get_request_details",
    description="Retrieve status and details of a previously submitted AI operations request.",
)
def get_request_details_tool(org_id: str, employee_id: str, request_id: str) -> dict:
    from app.db.session import SessionLocal
    from app.models.entities import Employee
    from app.services.mcp_service import MCPToolExecutor

    with SessionLocal() as db:
        emp = db.query(Employee).filter(Employee.id == employee_id, Employee.org_id == org_id).first()
        if not emp:
            return {"error": "Unauthorized employee context."}
        return MCPToolExecutor(db).execute_sync(
            employee=emp,
            tool_name="get_request_details",
            payload={"request_id": request_id},
        )


if __name__ == "__main__":
    transport = os.getenv("MCP_TRANSPORT", "stdio")
    mcp.run(transport=transport)
