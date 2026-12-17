from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.security import ADMIN_ROLES, enforce_rate_limit, get_current_employee, require_roles
from app.db.session import get_db
from app.models.entities import Document, Employee
from app.rag.ingestion import ALLOWED_CATEGORIES, ingest_document
from app.rag.retriever import search_knowledge_base
from app.schemas.api_schemas import DocumentOut
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/knowledge", tags=["Knowledge Base"], dependencies=[Depends(enforce_rate_limit)])


@router.get("/documents", response_model=List[DocumentOut])
def list_documents(
    category: Optional[str] = None,
    current_employee: Employee = Depends(get_current_employee),
    db: Session = Depends(get_db),
):
    q = db.query(Document).filter(Document.org_id == current_employee.org_id, Document.is_active.is_(True))
    if category:
        q = q.filter(Document.category == category)
    return q.order_by(Document.created_at.desc()).all()


@router.post("/documents", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    title: str = Form(...),
    category: str = Form(...),
    department: str = Form("General"),
    file: UploadFile = File(...),
    admin_user: Employee = Depends(require_roles(ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    if category not in ALLOWED_CATEGORIES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid category. Allowed: {sorted(ALLOWED_CATEGORIES)}",
        )
    content = await file.read()
    try:
        doc = ingest_document(
            db,
            org_id=admin_user.org_id,
            title=title,
            category=category,
            department=department,
            filename=file.filename or "document.txt",
            content_bytes=content,
            uploaded_by=admin_user.id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    record_audit_log(
        db,
        org_id=admin_user.org_id,
        actor_id=admin_user.id,
        actor_email=admin_user.email,
        action="knowledge.upload",
        resource_type="document",
        resource_id=doc.id,
        outcome="success",
        details={"title": doc.title, "category": doc.category, "chunks": doc.chunk_count},
    )
    return doc


@router.get("/search")
def search_docs(
    q: str,
    category: Optional[str] = None,
    current_employee: Employee = Depends(get_current_employee),
    db: Session = Depends(get_db),
):
    return {
        "matches": search_knowledge_base(
            db,
            org_id=current_employee.org_id,
            query=q,
            category=category,
        )
    }


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: str,
    admin_user: Employee = Depends(require_roles(ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    doc = (
        db.query(Document)
        .filter(Document.id == document_id, Document.org_id == admin_user.org_id)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    doc.is_active = False
    db.commit()
    record_audit_log(
        db,
        org_id=admin_user.org_id,
        actor_id=admin_user.id,
        actor_email=admin_user.email,
        action="knowledge.deactivate",
        resource_type="document",
        resource_id=doc.id,
        outcome="success",
    )
