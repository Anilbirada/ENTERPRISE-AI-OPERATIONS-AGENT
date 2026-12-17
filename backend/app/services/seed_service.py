from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.models.entities import Document, Employee, Organization
from app.rag.ingestion import ingest_document

SEED_POLICIES = [
    (
        "Annual & Sick Leave Policy",
        "HR Policies",
        "HR",
        "hr_leave_policy.txt",
        (
            "Enterprise Annual Leave & Sick Leave Policy (Effective 2026):\n"
            "1. Annual Leave: Full-time employees receive 22 business days of paid annual leave per calendar year, "
            "accrued monthly. Up to 5 unused days may be carried over into Q1 of the following year.\n"
            "2. Sick Leave: Employees are entitled to up to 12 paid sick leave days per year. "
            "Absences exceeding 3 consecutive business days require a medical certificate.\n"
            "3. Work From Home (WFH) Policy: Eligible employees may work remotely up to 2 days per week "
            "with manager alignment and active core hours (10:00 AM - 4:00 PM)."
        ),
    ),
    (
        "IT Access & Support Policy",
        "IT Policies",
        "IT",
        "it_access_policy.txt",
        (
            "Enterprise IT Support & System Access Policy:\n"
            "1. Password Reset: Employees can reset their SSO password via the self-service identity portal "
            "using MFA verification, or open an IT support ticket for locked accounts.\n"
            "2. Sensitive System Access: Access to Finance Dashboard, Production Databases, and Admin Consoles "
            "requires a formal access request and mandatory manager approval before provisioning.\n"
            "3. Hardware Issues: Broken laptops or peripherals should be reported via an IT Support Ticket."
        ),
    ),
    (
        "Administration & Facilities Policy",
        "Administration Policies",
        "Admin",
        "admin_facilities_policy.txt",
        (
            "Administration & Facilities Standard Operating Procedure:\n"
            "1. Office Access Cards: Lost or new office access cards require an Administration support request "
            "with employee badge verification.\n"
            "2. Equipment & Maintenance: Office equipment issues and facility maintenance requests are routed "
            "to the Administration team for same-day triage."
        ),
    ),
]


def seed_development_data(db: Session) -> None:
    """Seed realistic development data ONLY when APP_ENV == 'development' and DB is empty."""
    settings = get_settings()
    if settings.APP_ENV != "development":
        return

    if db.query(Organization).first() is not None:
        return

    org = Organization(name="Acme Enterprise Corp", slug="acme-enterprise")
    db.add(org)
    db.flush()

    emp_user = Employee(
        org_id=org.id,
        employee_code="EMP-1001",
        email="alice.employee@acme.internal",
        full_name="Alice Carter",
        department="Engineering",
        title="Senior Software Engineer",
        role="employee",
        hashed_password=hash_password("EmployeeDev!2026"),
        is_active=True,
    )
    mgr_user = Employee(
        org_id=org.id,
        employee_code="MGR-2001",
        email="bob.manager@acme.internal",
        full_name="Bob Vance",
        department="Finance",
        title="Operations Manager",
        role="manager",
        hashed_password=hash_password("ManagerDev!2026"),
        is_active=True,
    )
    admin_user = Employee(
        org_id=org.id,
        employee_code="ADM-3001",
        email="carol.admin@acme.internal",
        full_name="Carol Danvers",
        department="IT",
        title="Principal IT Security Admin",
        role="super_admin",
        hashed_password=hash_password("AdminDev!2026"),
        is_active=True,
    )
    db.add_all([emp_user, mgr_user, admin_user])
    db.commit()
    db.refresh(admin_user)

    for title, category, dept, filename, text in SEED_POLICIES:
        if not db.query(Document).filter(Document.title == title, Document.org_id == org.id).first():
            ingest_document(
                db,
                org_id=org.id,
                title=title,
                category=category,
                department=dept,
                filename=filename,
                content_bytes=text.encode("utf-8"),
                uploaded_by=admin_user.id,
            )
