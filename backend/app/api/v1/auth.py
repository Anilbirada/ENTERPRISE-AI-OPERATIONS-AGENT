from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import (
    ADMIN_ROLES,
    create_access_token,
    enforce_rate_limit,
    get_current_employee,
    hash_password,
    require_roles,
    verify_password,
)
from app.db.session import get_db
from app.models.entities import Employee
from app.schemas.api_schemas import EmployeeCreate, EmployeeOut, LoginRequest, TokenResponse
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/auth", tags=["Authentication & Employees"], dependencies=[Depends(enforce_rate_limit)])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    employee = db.query(Employee).filter(Employee.email == payload.email).first()
    if not employee or not verify_password(payload.password, employee.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not employee.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Employee account is inactive.",
        )

    token = create_access_token(
        subject=employee.id,
        org_id=employee.org_id,
        role=employee.role,
    )
    record_audit_log(
        db,
        org_id=employee.org_id,
        actor_id=employee.id,
        actor_email=employee.email,
        action="auth.login",
        resource_type="employee",
        resource_id=employee.id,
        outcome="success",
    )
    return TokenResponse(access_token=token, employee=EmployeeOut.model_validate(employee))


@router.get("/me", response_model=EmployeeOut)
def me(current_employee: Employee = Depends(get_current_employee)):
    return current_employee


@router.get("/employees", response_model=List[EmployeeOut])
def list_employees(
    current_employee: Employee = Depends(get_current_employee),
    db: Session = Depends(get_db),
):
    return (
        db.query(Employee)
        .filter(Employee.org_id == current_employee.org_id)
        .order_by(Employee.full_name.asc())
        .all()
    )


@router.post("/employees", response_model=EmployeeOut, status_code=status.HTTP_201_CREATED)
def create_employee(
    payload: EmployeeCreate,
    admin_user: Employee = Depends(require_roles(ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    if db.query(Employee).filter(Employee.email == payload.email).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered.")

    emp = Employee(
        org_id=admin_user.org_id,
        employee_code=payload.employee_code,
        email=payload.email,
        full_name=payload.full_name,
        department=payload.department,
        title=payload.title,
        role=payload.role,
        hashed_password=hash_password(payload.password),
        is_active=True,
    )
    db.add(emp)
    db.commit()
    db.refresh(emp)

    record_audit_log(
        db,
        org_id=admin_user.org_id,
        actor_id=admin_user.id,
        actor_email=admin_user.email,
        action="employee.create",
        resource_type="employee",
        resource_id=emp.id,
        outcome="success",
        details={"created_email": emp.email, "role": emp.role},
    )
    return emp
