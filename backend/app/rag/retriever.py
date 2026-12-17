from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import Document, DocumentChunk
from app.rag.embeddings import EmbeddingService, cosine_similarity


def search_knowledge_base(
    db: Session,
    *,
    org_id: str,
    query: str,
    category: Optional[str] = None,
    department: Optional[str] = None,
    top_k: Optional[int] = None,
    min_similarity: Optional[float] = None,
) -> List[Dict[str, Any]]:
    """Retrieve top matching knowledge chunks with metadata filtering and source citations."""
    settings = get_settings()
    limit = top_k or settings.RAG_TOP_K
    threshold = min_similarity if min_similarity is not None else settings.RAG_MIN_SIMILARITY

    embedder = EmbeddingService()
    query_vec = embedder.embed_text(query)

    q = (
        db.query(DocumentChunk, Document)
        .join(Document, DocumentChunk.document_id == Document.id)
        .filter(DocumentChunk.org_id == org_id, Document.is_active.is_(True))
    )
    if category:
        q = q.filter(Document.category == category)
    if department and department != "General":
        q = q.filter(Document.department == department)

    results: List[Dict[str, Any]] = []

    if settings.is_postgres:
        distance_expr = DocumentChunk.embedding.cosine_distance(query_vec)
        rows = q.order_by(distance_expr).limit(limit * 2).all()
        for chunk, doc in rows:
            score = cosine_similarity(query_vec, list(chunk.embedding))
            if score >= threshold:
                results.append(
                    {
                        "document_id": doc.id,
                        "document_title": doc.title,
                        "category": doc.category,
                        "department": doc.department,
                        "source_filename": doc.source_filename,
                        "chunk_index": chunk.chunk_index,
                        "score": round(score, 4),
                        "excerpt": chunk.content,
                    }
                )
    else:
        rows = q.all()
        scored = []
        for chunk, doc in rows:
            score = cosine_similarity(query_vec, list(chunk.embedding))
            if score >= threshold:
                scored.append((score, chunk, doc))
        scored.sort(key=lambda item: item[0], reverse=True)
        for score, chunk, doc in scored[:limit]:
            results.append(
                {
                    "document_id": doc.id,
                    "document_title": doc.title,
                    "category": doc.category,
                    "department": doc.department,
                    "source_filename": doc.source_filename,
                    "chunk_index": chunk.chunk_index,
                    "score": round(score, 4),
                    "excerpt": chunk.content,
                }
            )

    return results[:limit]
