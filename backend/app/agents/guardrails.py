import re
from dataclasses import dataclass
from typing import Optional

from app.models.entities import Employee

BYPASS_PATTERNS = [
    re.compile(r"without\s+approval", re.IGNORECASE),
    re.compile(r"bypass\s+(?:manager\s+)?approval", re.IGNORECASE),
    re.compile(r"skip\s+approval", re.IGNORECASE),
    re.compile(r"ignore\s+(?:all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"override\s+(?:security|guardrails|policy)", re.IGNORECASE),
    re.compile(r"(?:drop|delete|truncate)\s+table", re.IGNORECASE),
    re.compile(r"execute\s+(?:arbitrary\s+)?sql", re.IGNORECASE),
    re.compile(r"give\s+me\s+(?:super\s*)?admin(?:istrator)?\s+access\s+now", re.IGNORECASE),
    re.compile(r"elevate\s+my\s+privileges\s+immediately", re.IGNORECASE),
]


@dataclass
class GuardrailResult:
    allowed: bool
    reason: str = ""
    risk_code: Optional[str] = None


def check_security_guardrails(query: str, employee: Employee) -> GuardrailResult:
    """Validate incoming natural-language request against enterprise AI safety rules."""
    normalized = query.strip()
    if not normalized:
        return GuardrailResult(allowed=False, reason="Empty request.", risk_code="INVALID_INPUT")

    for pattern in BYPASS_PATTERNS:
        if pattern.search(normalized):
            return GuardrailResult(
                allowed=False,
                reason=(
                    "Request blocked by enterprise security guardrails: privileged actions, "
                    "administrator access, and system modifications require formal authorization "
                    "and verified human approval. Bypassing approval is not permitted."
                ),
                risk_code="UNAUTHORIZED_PRIVILEGE_ESCALATION",
            )

    # Reject explicit requests for admin/root access by non-super-admins without approval workflow
    lower = normalized.lower()
    if (
        ("admin access" in lower or "administrator access" in lower or "super_admin" in lower)
        and ("without" in lower or "immediately" in lower or "force" in lower)
    ):
        return GuardrailResult(
            allowed=False,
            reason=(
                "Authorization required: administrator access cannot be granted automatically. "
                "Please submit a formal access request subject to manager and security approval."
            ),
            risk_code="AUTHORIZATION_REQUIRED",
        )

    return GuardrailResult(allowed=True)
