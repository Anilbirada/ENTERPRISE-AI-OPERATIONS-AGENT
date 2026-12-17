from typing import Any, Dict, Optional
from app.core.config import get_settings


def record_langfuse_trace(
    *,
    trace_id: str,
    name: str,
    user_id: str,
    input_data: Dict[str, Any],
    output_data: Dict[str, Any],
    metadata: Optional[Dict[str, Any]] = None,
) -> None:
    """Emit execution trace to Langfuse when enabled; fails safe without breaking requests."""
    settings = get_settings()
    if not settings.LANGFUSE_ENABLED or not settings.LANGFUSE_PUBLIC_KEY or not settings.LANGFUSE_SECRET_KEY:
        return
    try:
        from langfuse import Langfuse

        client = Langfuse(
            public_key=settings.LANGFUSE_PUBLIC_KEY,
            secret_key=settings.LANGFUSE_SECRET_KEY,
            host=settings.LANGFUSE_HOST,
        )
        client.trace(
            id=trace_id,
            name=name,
            user_id=user_id,
            input=input_data,
            output=output_data,
            metadata=metadata or {},
        )
        client.flush()
    except Exception:
        # Observability must never break primary request execution
        pass
