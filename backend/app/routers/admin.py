import json
import time
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import AuditLog, HealthVectorDocument, User
from app.schemas import AdminStatusUpdateIn, AdminUserOut, AuditLogOut
from app.security.rbac import require_admin
from app.utils.audit import record_audit_event

router = APIRouter(prefix="/api/v1/admin", tags=["System Administration (Non-PHI)"])

SERVER_START_TIME = time.monotonic()


@router.get("/system-health")
def get_system_health(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    db_status = "healthy"
    pgvector_status = "unavailable (sqlite test mode)"
    try:
        db.execute(text("SELECT 1"))
        if db.bind is not None and db.bind.dialect.name == "postgresql":
            ext = db.execute(text("SELECT extname FROM pg_extension WHERE extname = 'vector'")).first()
            pgvector_status = "active (pgvector enabled)" if ext else "missing extension"
    except Exception as exc:
        db_status = f"error: {exc}"

    vector_doc_count = db.query(HealthVectorDocument).count()
    uptime_seconds = round(time.monotonic() - SERVER_START_TIME, 1)

    return {
        "service": "CareBeacon FastAPI",
        "status": "operational" if db_status == "healthy" else "degraded",
        "uptime_seconds": uptime_seconds,
        "database_status": db_status,
        "pgvector_status": pgvector_status,
        "vector_document_count": vector_doc_count,
        "phi_exposed": False,
    }


@router.get("/audit-logs", response_model=List[AuditLogOut])
def get_audit_logs(
    limit: int = Query(50, ge=1, le=200),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    rows = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(limit).all()
    return [
        AuditLogOut(
            id=r.id,
            actor_id=r.actor_id,
            event_type=r.event_type,
            timestamp=r.timestamp,
            metadata=json.loads(r.metadata_json or "{}"),
            contains_phi=r.contains_phi,
        )
        for r in rows
    ]


@router.get("/users", response_model=List[AdminUserOut])
def list_accounts_non_phi(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [
        AdminUserOut(
            id=u.id,
            full_name=u.full_name,
            email=u.email,
            role=u.role,
            account_status=u.account_status,
            created_at=u.created_at,
        )
        for u in users
    ]


@router.patch("/users/{user_id}/status", response_model=AdminUserOut)
def update_account_status(
    user_id: str,
    payload: AdminStatusUpdateIn,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    target.account_status = payload.account_status
    db.commit()
    db.refresh(target)
    record_audit_event(
        db,
        "ADMIN_ACCOUNT_STATUS_CHANGED",
        actor_id=admin.id,
        metadata={"target_user_id": target.id, "new_status": payload.account_status},
    )
    return AdminUserOut(
        id=target.id,
        full_name=target.full_name,
        email=target.email,
        role=target.role,
        account_status=target.account_status,
        created_at=target.created_at,
    )
