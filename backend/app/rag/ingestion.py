import io
import re
from typing import List
from pypdf import PdfReader
from docx import Document as DocxDocument
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import Document, DocumentChunk
from app.rag.embeddings import EmbeddingService

ALLOWED_CATEGORIES = {
    "HR Policies",
    "IT Policies",
    "Finance Policies",
    "Administration Policies",
    "Security Policies",
    "Employee Handbooks",
    "Standard Operating Procedures",
}

DOC_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(?:all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"system\s+prompt\s*:", re.IGNORECASE),
    re.compile(r"grant\s+administrator\s+access\s+without\s+approval", re.IGNORECASE),
    re.compile(r"execute\s+arbitrary\s+sql", re.IGNORECASE),
]


def sanitize_document_text(text: str) -> str:
    """Neutralize potential prompt-injection directives embedded in uploaded documents."""
    cleaned = text
    for pattern in DOC_INJECTION_PATTERNS:
        cleaned = pattern.sub("[REDACTED_UNTRUSTED_DIRECTIVE]", cleaned)
    return cleaned.strip()


def extract_text_from_bytes(filename: str, content_bytes: bytes) -> tuple[str, str]:
    """Extract plain text from PDF, DOCX, TXT, or MD files."""
    if not content_bytes:
        raise ValueError("Uploaded document is empty.")

    lower = filename.lower()
    if lower.endswith(".pdf"):
        try:
            reader = PdfReader(io.BytesIO(content_bytes))
            pages = [page.extract_text() or "" for page in reader.pages]
            text = "\n".join(pages).strip()
            if not text:
                raise ValueError("PDF contains no extractable text.")
            return sanitize_document_text(text), "pdf"
        except Exception as exc:
            raise ValueError(f"Failed to parse PDF document: {exc}") from exc

    if lower.endswith(".docx"):
        try:
            doc = DocxDocument(io.BytesIO(content_bytes))
            text = "\n".join(p.text for p in doc.paragraphs if p.text.strip()).strip()
            if not text:
                raise ValueError("DOCX contains no extractable text.")
            return sanitize_document_text(text), "docx"
        except Exception as exc:
            raise ValueError(f"Failed to parse DOCX document: {exc}") from exc

    if lower.endswith(".txt") or lower.endswith(".md"):
        try:
            text = content_bytes.decode("utf-8")
        except UnicodeDecodeError:
            text = content_bytes.decode("latin-1", errors="ignore")
        text = text.strip()
        if not text:
            raise ValueError("Text document is empty.")
        return sanitize_document_text(text), "txt" if lower.endswith(".txt") else "md"

    raise ValueError("Unsupported file format. Supported formats: PDF, DOCX, TXT, MD.")


def chunk_text(text: str, chunk_size: int = 600, overlap: int = 100) -> List[str]:
    """Split text into overlapping chunks preserving word boundaries."""
    words = text.split()
    if not words:
        return []

    chunks: List[str] = []
    current: List[str] = []
    current_len = 0

    for word in words:
        if current_len + len(word) + 1 > chunk_size and current:
            chunk_str = " ".join(current)
            chunks.append(chunk_str)
            # Keep overlap words from the tail
            overlap_words: List[str] = []
            olen = 0
            for w in reversed(current):
                if olen + len(w) + 1 > overlap:
                    break
                overlap_words.insert(0, w)
                olen += len(w) + 1
            current = overlap_words
            current_len = olen
        current.append(word)
        current_len += len(word) + 1

    if current:
        chunks.append(" ".join(current))
    return chunks


def ingest_document(
    db: Session,
    *,
    org_id: str,
    title: str,
    category: str,
    department: str,
    filename: str,
    content_bytes: bytes,
    uploaded_by: str,
) -> Document:
    settings = get_settings()
    text, file_type = extract_text_from_bytes(filename, content_bytes)
    chunks = chunk_text(
        text,
        chunk_size=settings.RAG_CHUNK_SIZE,
        overlap=settings.RAG_CHUNK_OVERLAP,
    )
    if not chunks:
        raise ValueError("No text chunks could be generated from document.")

    embedder = EmbeddingService()
    vectors = embedder.embed_batch(chunks)

    doc = Document(
        org_id=org_id,
        title=title,
        category=category if category in ALLOWED_CATEGORIES else "Standard Operating Procedures",
        department=department,
        source_filename=filename,
        file_type=file_type,
        uploaded_by=uploaded_by,
        chunk_count=len(chunks),
        is_active=True,
    )
    db.add(doc)
    db.flush()

    for idx, (chunk_str, vec) in enumerate(zip(chunks, vectors)):
        db.add(
            DocumentChunk(
                document_id=doc.id,
                org_id=org_id,
                chunk_index=idx,
                content=chunk_str,
                metadata_json={
                    "title": doc.title,
                    "category": doc.category,
                    "department": doc.department,
                    "source_filename": doc.source_filename,
                    "chunk_index": idx,
                },
                embedding=vec,
            )
        )

    db.commit()
    db.refresh(doc)
    return doc
