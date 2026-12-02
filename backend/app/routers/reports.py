import os
from datetime import datetime, timedelta, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import ClinicalSummaryReport, User
from app.schemas import ReportGenerateIn, ReportOut
from app.security.rbac import authorize_health_read, get_current_user
from app.services.report_service import generate_clinic_pdf
from app.utils.audit import record_audit_event

router = APIRouter(prefix="/api/v1/reports", tags=["Clinic PDF Reports"])


def _to_out(r: ClinicalSummaryReport) -> ReportOut:
    return ReportOut(
        id=r.id,
        user_id=r.user_id,
        generated_by_user_id=r.generated_by_user_id,
        date_range_start=r.date_range_start,
        date_range_end=r.date_range_end,
        includes_non_mda_header=r.includes_non_mda_header,
        created_at=r.created_at,
    )


@router.post("/generate", response_model=ReportOut, status_code=status.HTTP_201_CREATED)
def create_report(
    payload: ReportGenerateIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target_id = payload.user_id or current_user.id
    target_user = authorize_health_read(target_id, current_user, db)

    end_dt = payload.end_date or datetime.now(timezone.utc)
    if end_dt.tzinfo is None:
        end_dt = end_dt.replace(tzinfo=timezone.utc)
    if payload.start_date:
        start_dt = payload.start_date
        if start_dt.tzinfo is None:
            start_dt = start_dt.replace(tzinfo=timezone.utc)
    else:
        days = payload.days or 30
        start_dt = end_dt - timedelta(days=days)

    report = generate_clinic_pdf(db, target_user, current_user.id, start_dt, end_dt)
    record_audit_event(db, "CLINIC_PDF_GENERATED", actor_id=current_user.id, metadata={"report_id": report.id})
    return _to_out(report)


@router.get("", response_model=List[ReportOut])
def list_reports(
    user_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target_id = user_id or current_user.id
    authorize_health_read(target_id, current_user, db)
    rows = (
        db.query(ClinicalSummaryReport)
        .filter(ClinicalSummaryReport.user_id == target_id)
        .order_by(ClinicalSummaryReport.created_at.desc())
        .limit(30)
        .all()
    )
    return [_to_out(r) for r in rows]


@router.get("/{report_id}/download")
def download_report(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = db.query(ClinicalSummaryReport).filter(ClinicalSummaryReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")

    authorize_health_read(report.user_id, current_user, db)
    if not os.path.exists(report.pdf_file_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="PDF file missing on server")

    record_audit_event(db, "CLINIC_PDF_DOWNLOADED", actor_id=current_user.id, metadata={"report_id": report.id})
    return FileResponse(
        report.pdf_file_path,
        media_type="application/pdf",
        filename=os.path.basename(report.pdf_file_path),
    )
