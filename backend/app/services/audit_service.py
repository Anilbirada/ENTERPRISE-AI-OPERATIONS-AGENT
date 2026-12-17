from typing import Any, Dict, Optional
from sqlalchemy.orm import Session

from app.core.logging_config import redact_sensitive_text
from app.models.entities import AuditLog


def _redact_dict(data: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if not data:
        return {}
    redacted: Dict[str, Any] = {}
    sensitive_keys = {"password", "hashed_password", "token", "secret", "api_key", "authorization"}
    for k, v in data.items():
        if k.lower() in sensitive_keys:
            redacted[k] = "[REDACTED]"
        elif isinstance(v, str):
            redacted[k] = redact_sensitive_text(v)
        elif isinstance(v, dict):
            redacted[k] = _redact_dict(v)
        else:
            redacted[k] = v
    return redacted


def record_audit_log(
    db: Session,
    *,
    org_id: str,
    action: str,
    resource_type: str,
    outcome: str,
    actor_id: Optional[str] = None,
    actor_email: Optional[str] = None,
    resource_id: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
    trace_id: Optional[str] = None,
) -> AuditLog:
    entry = AuditLog(
        org_id=org_id,
        actor_id=actor_id,
        actor_email=actor_email,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        outcome=outcome,
        details_json=_redact_dict(details),
        trace_id=trace_id,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry
