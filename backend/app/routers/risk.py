import json
from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import RiskAssessment, User
from app.notifications.alert_manager import create_and_dispatch_alert
from app.risk_engine.engine import evaluate_user_risk
from app.schemas import RiskAssessmentOut
from app.security.rbac import authorize_health_read, get_current_user, require_primary_user

router = APIRouter(prefix="/api/v1/risk", tags=["Risk Assessment"])


def _to_out(r: RiskAssessment) -> RiskAssessmentOut:
    return RiskAssessmentOut(
        id=r.id,
        user_id=r.user_id,
        risk_level=r.risk_level,
        triggering_metrics=json.loads(r.triggering_metrics_json or "[]"),
        anomaly_duration_hrs=r.anomaly_duration_hrs,
        daily_alert_count=r.daily_alert_count,
        spo2_critical_flag=r.spo2_critical_flag,
        ml_anomaly_score=r.ml_anomaly_score,
        explanation_text=r.explanation_text,
        evaluated_at=r.evaluated_at,
    )


@router.post("/evaluate", response_model=RiskAssessmentOut)
def run_risk_analysis(
    current_user: User = Depends(require_primary_user),
    db: Session = Depends(get_db),
):
    assessment = evaluate_user_risk(db, current_user.id)
    if assessment.risk_level in ("MODERATE_UNFIT", "HIGH_EMERGENCY"):
        severity = "HIGH" if assessment.risk_level == "HIGH_EMERGENCY" else "MODERATE"
        create_and_dispatch_alert(
            db=db,
            user_id=current_user.id,
            alert_type="RISK",
            risk_severity=severity,
            message=assessment.explanation_text,
            assessment_id=assessment.id,
            bypass_cooldown=assessment.spo2_critical_flag,
        )
    return _to_out(assessment)


@router.get("/current", response_model=RiskAssessmentOut)
def get_current_risk(
    user_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target_id = user_id or current_user.id
    authorize_health_read(target_id, current_user, db)

    latest = (
        db.query(RiskAssessment)
        .filter(RiskAssessment.user_id == target_id)
        .order_by(RiskAssessment.evaluated_at.desc())
        .first()
    )
    if not latest:
        latest = evaluate_user_risk(db, target_id)
    return _to_out(latest)


@router.get("/history", response_model=List[RiskAssessmentOut])
def get_risk_history(
    user_id: Optional[str] = Query(None),
    limit: int = Query(30, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target_id = user_id or current_user.id
    authorize_health_read(target_id, current_user, db)

    rows = (
        db.query(RiskAssessment)
        .filter(RiskAssessment.user_id == target_id)
        .order_by(RiskAssessment.evaluated_at.desc())
        .limit(limit)
        .all()
    )
    return [_to_out(r) for r in rows]
