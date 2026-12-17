import time
from typing import Any, Dict, List, Optional, TypedDict
import uuid

from langgraph.graph import END, StateGraph
from sqlalchemy.orm import Session

from app.agents.guardrails import check_security_guardrails
from app.agents.observability import record_langfuse_trace
from app.core.config import get_settings
from app.models.entities import AIRequest, Employee
from app.services.audit_service import record_audit_log
from app.services.mcp_service import MCPToolError, MCPToolExecutor


class AgentState(TypedDict, total=False):
    query: str
    department_hint: Optional[str]
    request_id: str
    trace_id: str
    intent: str
    department: str
    guardrail_passed: bool
    guardrail_reason: str
    citations: List[Dict[str, Any]]
    tool_used: Optional[str]
    tool_output: Dict[str, Any]
    ticket_number: Optional[str]
    approval_id: Optional[str]
    status: str
    response_text: str
    token_usage: int
    error_message: Optional[str]


def _classify_intent_deterministic(query: str, department_hint: Optional[str]) -> tuple[str, str]:
    q = query.lower()

    # Department detection
    department = department_hint or "General"
    if department == "General":
        if any(k in q for k in ("leave", "sick", "vacation", "wfh", "work from home", "hr", "benefit", "handbook")):
            department = "HR"
        elif any(k in q for k in ("laptop", "vpn", "password", "software", "it ", "computer", "email", "dashboard", "access")):
            department = "IT"
        elif any(k in q for k in ("finance", "expense", "reimbursement", "invoice", "payroll", "budget")):
            department = "Finance"
        elif any(k in q for k in ("office", "access card", "badge", "maintenance", "desk", "equipment", "admin")):
            department = "Admin"
        elif any(k in q for k in ("security", "phishing", "mfa", "breach", "compliance")):
            department = "Security"

    # Intent detection
    if any(k in q for k in ("ticket status", "status of ticket", "tkt-")):
        return "ticket_status", department

    if any(k in q for k in ("need access", "request access", "grant me access", "access to ", "permission to ")):
        if "finance" in q:
            department = "Finance"
        return "access_request", department

    if any(
        k in q
        for k in (
            "create an it support ticket",
            "create a support ticket",
            "create support ticket",
            "open a ticket",
            "not working",
            "broken",
            "report an equipment issue",
            "maintenance request",
            "new office access card",
        )
    ):
        return "support_ticket", department

    if any(k in q for k in ("who is", "find employee", "employee lookup", "contact for")):
        return "employee_lookup", department

    return "policy_question", department


class EnterpriseAgentOrchestrator:
    """LangGraph-based Enterprise AI Operations Agent."""

    def __init__(self, db: Session, employee: Employee):
        self.db = db
        self.employee = employee
        self.settings = get_settings()
        self.mcp = MCPToolExecutor(db)
        self.graph = self._build_graph()

    def _build_graph(self):
        workflow = StateGraph(AgentState)
        workflow.add_node("security_guardrail", self._node_security_guardrail)
        workflow.add_node("classify_intent", self._node_classify_intent)
        workflow.add_node("rag_agent", self._node_rag_agent)
        workflow.add_node("tool_agent", self._node_tool_agent)
        workflow.add_node("generate_response", self._node_generate_response)

        workflow.set_entry_point("security_guardrail")
        workflow.add_conditional_edges(
            "security_guardrail",
            lambda s: "classify_intent" if s.get("guardrail_passed") else "generate_response",
            {
                "classify_intent": "classify_intent",
                "generate_response": "generate_response",
            },
        )
        workflow.add_conditional_edges(
            "classify_intent",
            lambda s: "rag_agent" if s.get("intent") == "policy_question" else "tool_agent",
            {
                "rag_agent": "rag_agent",
                "tool_agent": "tool_agent",
            },
        )
        workflow.add_edge("rag_agent", "generate_response")
        workflow.add_edge("tool_agent", "generate_response")
        workflow.add_edge("generate_response", END)
        return workflow.compile()

    def _node_security_guardrail(self, state: AgentState) -> AgentState:
        result = check_security_guardrails(state["query"], self.employee)
        if not result.allowed:
            record_audit_log(
                self.db,
                org_id=self.employee.org_id,
                actor_id=self.employee.id,
                actor_email=self.employee.email,
                action="agent.security_guardrail",
                resource_type="ai_request",
                resource_id=state["request_id"],
                outcome="denied",
                details={"risk_code": result.risk_code, "query": state["query"]},
                trace_id=state["trace_id"],
            )
            return {
                "guardrail_passed": False,
                "guardrail_reason": result.reason,
                "intent": "unauthorized_request",
                "department": "Security",
                "status": "blocked",
            }
        return {"guardrail_passed": True, "guardrail_reason": ""}

    def _node_classify_intent(self, state: AgentState) -> AgentState:
        intent, department = _classify_intent_deterministic(
            state["query"], state.get("department_hint")
        )
        return {"intent": intent, "department": department}

    def _node_rag_agent(self, state: AgentState) -> AgentState:
        try:
            out = self.mcp.execute_sync(
                employee=self.employee,
                tool_name="search_policy",
                payload={
                    "query": state["query"],
                    "department": None if state.get("department") == "General" else state.get("department"),
                    "top_k": self.settings.RAG_TOP_K,
                },
                ai_request_id=state["request_id"],
                trace_id=state["trace_id"],
            )
            matches = out.get("matches", [])
            # Fallback without department filter if department-filtered search yielded nothing
            if not matches and state.get("department") != "General":
                out = self.mcp.execute_sync(
                    employee=self.employee,
                    tool_name="search_policy",
                    payload={"query": state["query"], "top_k": self.settings.RAG_TOP_K},
                    ai_request_id=state["request_id"],
                    trace_id=state["trace_id"],
                )
                matches = out.get("matches", [])
            return {
                "citations": matches,
                "tool_used": "search_policy",
                "tool_output": out,
                "status": "completed",
            }
        except MCPToolError as exc:
            return {
                "citations": [],
                "tool_used": "search_policy",
                "status": "failed",
                "error_message": str(exc),
            }

    def _node_tool_agent(self, state: AgentState) -> AgentState:
        intent = state["intent"]
        query = state["query"]
        dept = state.get("department", "IT")

        try:
            if intent == "support_ticket":
                priority = "high" if any(w in query.lower() for w in ("urgent", "not working", "broken", "down")) else "medium"
                out = self.mcp.execute_sync(
                    employee=self.employee,
                    tool_name="create_support_ticket",
                    payload={
                        "subject": query[:120],
                        "description": query,
                        "category": dept if dept != "General" else "IT",
                        "priority": priority,
                        "assigned_department": dept if dept != "General" else "IT",
                        "idempotency_key": f"req-{state['request_id']}",
                    },
                    ai_request_id=state["request_id"],
                    trace_id=state["trace_id"],
                )
                return {
                    "tool_used": "create_support_ticket",
                    "tool_output": out,
                    "ticket_number": out.get("ticket_number"),
                    "status": "completed",
                }

            if intent == "access_request":
                # Also search relevant access policy
                policy_out = self.mcp.execute_sync(
                    employee=self.employee,
                    tool_name="search_policy",
                    payload={"query": query, "top_k": 3},
                    ai_request_id=state["request_id"],
                    trace_id=state["trace_id"],
                )
                resource_name = self._extract_resource_name(query)
                out = self.mcp.execute_sync(
                    employee=self.employee,
                    tool_name="submit_access_request",
                    payload={
                        "resource_name": resource_name,
                        "justification": query,
                        "required_role": "manager",
                        "idempotency_key": f"acc-{state['request_id']}",
                    },
                    ai_request_id=state["request_id"],
                    trace_id=state["trace_id"],
                )
                return {
                    "citations": policy_out.get("matches", []),
                    "tool_used": "submit_access_request",
                    "tool_output": out,
                    "approval_id": out.get("approval_id"),
                    "status": "pending_approval",
                }

            if intent == "ticket_status":
                import re

                match = re.search(r"(TKT-[A-Z0-9]+)", query.upper())
                if not match:
                    return {
                        "status": "completed",
                        "response_text": "Please provide your ticket number (for example, TKT-XXXXXXXX) so I can check its status.",
                    }
                out = self.mcp.execute_sync(
                    employee=self.employee,
                    tool_name="get_ticket_status",
                    payload={"ticket_number": match.group(1)},
                    ai_request_id=state["request_id"],
                    trace_id=state["trace_id"],
                )
                return {
                    "tool_used": "get_ticket_status",
                    "tool_output": out,
                    "ticket_number": out.get("ticket_number"),
                    "status": "completed",
                }

            if intent == "employee_lookup":
                out = self.mcp.execute_sync(
                    employee=self.employee,
                    tool_name="search_employee",
                    payload={"query": query},
                    ai_request_id=state["request_id"],
                    trace_id=state["trace_id"],
                )
                return {
                    "tool_used": "search_employee",
                    "tool_output": out,
                    "status": "completed",
                }

            return {"status": "failed", "error_message": f"Unsupported intent: {intent}"}
        except MCPToolError as exc:
            return {
                "status": "failed" if exc.status_code != "denied" else "blocked",
                "error_message": str(exc),
            }

    def _node_generate_response(self, state: AgentState) -> AgentState:
        if state.get("response_text"):
            return {}

        if not state.get("guardrail_passed", True):
            return {"response_text": state.get("guardrail_reason", "Request blocked by security policy.")}

        if state.get("status") == "failed":
            return {
                "response_text": f"I could not complete your request due to a system error: {state.get('error_message', 'Unknown error')}."
            }

        intent = state.get("intent")
        citations = state.get("citations", [])
        tool_out = state.get("tool_output", {})

        if intent == "policy_question":
            if not citations:
                return {
                    "response_text": (
                        "I could not find an approved company policy document matching your question. "
                        "Please contact HR or IT Operations directly, or upload the relevant policy to the Knowledge Base."
                    )
                }
            # Optionally synthesize via LLM if configured, otherwise grounded structured synthesis
            synthesized = self._synthesize_policy_answer(state["query"], citations)
            return {"response_text": synthesized, "token_usage": max(50, len(synthesized) // 4)}

        if intent == "support_ticket":
            tkt = tool_out.get("ticket_number", "N/A")
            dept = tool_out.get("assigned_department", "IT")
            return {
                "response_text": (
                    f"I have created support ticket **{tkt}** and routed it to the **{dept}** team. "
                    f"Current status: **{tool_out.get('status', 'open')}**."
                ),
                "token_usage": 85,
            }

        if intent == "access_request":
            approval_id = tool_out.get("approval_id", "N/A")
            resource = tool_out.get("resource_name", "requested resource")
            return {
                "response_text": (
                    f"Your access request for **{resource}** has been submitted for mandatory human manager approval "
                    f"(Approval ID: `{approval_id}`). No access has been granted yet; it will only be provisioned after a manager approves it."
                ),
                "token_usage": 95,
            }

        if intent == "ticket_status":
            return {
                "response_text": (
                    f"Ticket **{tool_out.get('ticket_number')}** ({tool_out.get('subject')}) is currently "
                    f"**{tool_out.get('status')}** (Priority: {tool_out.get('priority')}, Assigned: {tool_out.get('assigned_department')})."
                ),
                "token_usage": 60,
            }

        if intent == "employee_lookup":
            emps = tool_out.get("employees", [])
            if not emps:
                return {"response_text": "No matching active employees were found in your organization."}
            lines = [f"- {e['full_name']} ({e['title']}, {e['department']}) — {e['email']}" for e in emps]
            return {"response_text": "Matching employees:\n" + "\n".join(lines), "token_usage": 60}

        return {"response_text": "Request processed."}

    def _synthesize_policy_answer(self, query: str, citations: List[Dict[str, Any]]) -> str:
        context_block = "\n\n".join(
            f"[{c['document_title']} | {c['source_filename']}]: {c['excerpt']}"
            for c in citations[:3]
        )

        if self.settings.LLM_PROVIDER == "openai" and self.settings.OPENAI_API_KEY:
            try:
                from langchain_openai import ChatOpenAI

                llm = ChatOpenAI(model=self.settings.OPENAI_MODEL, api_key=self.settings.OPENAI_API_KEY, temperature=0)
                msg = llm.invoke(
                    f"Answer the employee's question strictly using the provided company policy excerpts. "
                    f"Cite the document title.\n\nExcerpts:\n{context_block}\n\nQuestion: {query}"
                )
                return str(msg.content)
            except Exception:
                pass

        if self.settings.LLM_PROVIDER == "anthropic" and self.settings.ANTHROPIC_API_KEY:
            try:
                from langchain_anthropic import ChatAnthropic

                llm = ChatAnthropic(model=self.settings.ANTHROPIC_MODEL, api_key=self.settings.ANTHROPIC_API_KEY, temperature=0)
                msg = llm.invoke(
                    f"Answer the employee's question strictly using the provided company policy excerpts. "
                    f"Cite the document title.\n\nExcerpts:\n{context_block}\n\nQuestion: {query}"
                )
                return str(msg.content)
            except Exception:
                pass

        top = citations[0]
        sources = ", ".join(dict.fromkeys(f"{c['document_title']} ({c['source_filename']})" for c in citations[:2]))
        return f"Based on **{sources}**:\n\n{top['excerpt']}"

    @staticmethod
    def _extract_resource_name(query: str) -> str:
        lower = query.lower()
        if "finance dashboard" in lower:
            return "Finance Dashboard"
        for marker in ("access to the ", "access to ", "permission to "):
            if marker in lower:
                idx = lower.index(marker) + len(marker)
                return query[idx:].strip(" .?!").title()[:150] or "Enterprise System"
        return "Enterprise System"

    def run(self, query: str, department_hint: Optional[str] = None) -> AIRequest:
        start = time.monotonic()
        request_id = str(uuid.uuid4())
        trace_id = str(uuid.uuid4())

        initial_state: AgentState = {
            "query": query,
            "department_hint": department_hint,
            "request_id": request_id,
            "trace_id": trace_id,
            "citations": [],
            "token_usage": 0,
        }

        final_state = self.graph.invoke(initial_state)
        latency_ms = int((time.monotonic() - start) * 1000)

        ai_req = AIRequest(
            id=request_id,
            org_id=self.employee.org_id,
            employee_id=self.employee.id,
            query=query,
            intent=final_state.get("intent", "unknown"),
            department=final_state.get("department", "General"),
            status=final_state.get("status", "completed"),
            response_text=final_state.get("response_text", ""),
            citations_json=final_state.get("citations", []),
            tool_used=final_state.get("tool_used"),
            approval_id=final_state.get("approval_id"),
            latency_ms=latency_ms,
            token_usage=final_state.get("token_usage", 0),
            trace_id=trace_id,
            error_message=final_state.get("error_message"),
        )
        self.db.add(ai_req)
        self.db.commit()
        self.db.refresh(ai_req)

        record_audit_log(
            self.db,
            org_id=self.employee.org_id,
            actor_id=self.employee.id,
            actor_email=self.employee.email,
            action="agent.execute",
            resource_type="ai_request",
            resource_id=ai_req.id,
            outcome="denied" if ai_req.status == "blocked" else ("error" if ai_req.status == "failed" else "success"),
            details={
                "intent": ai_req.intent,
                "department": ai_req.department,
                "tool_used": ai_req.tool_used,
                "approval_id": ai_req.approval_id,
                "latency_ms": latency_ms,
            },
            trace_id=trace_id,
        )

        record_langfuse_trace(
            trace_id=trace_id,
            name="enterprise_ai_operations_agent",
            user_id=self.employee.id,
            input_data={"query": query, "department_hint": department_hint},
            output_data={
                "intent": ai_req.intent,
                "status": ai_req.status,
                "tool_used": ai_req.tool_used,
            },
            metadata={"latency_ms": latency_ms, "org_id": self.employee.org_id},
        )
        return ai_req
