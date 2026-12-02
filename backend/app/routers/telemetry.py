from datetime import datetime, timedelta, timezone
from typing import List, Literal, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import HealthMeasurement, User
from app.notifications.alert_manager import create_and_dispatch_alert
from app.risk_engine.engine import evaluate_user_risk
from app.schemas import (
    GoogleFitSyncIn,
    ManualBloodPressureIn,
    SyncStatusOut,
    TelemetryBatchIn,
    TelemetryRecordIn,
    TelemetryRecordOut,
)
from app.security.rbac import authorize_health_read, get_current_user, require_primary_user
from app.services.baseline_service import compute_user_baselines
from app.services.telemetry_service import get_sync_status, sync_from_google_fit_api, upsert_telemetry_batch

router = APIRouter(prefix="/api/v1/telemetry", tags=["Telemetry & Wearables"])


def _to_out(m: HealthMeasurement) -> TelemetryRecordOut:
    return TelemetryRecordOut(
        id=m.id,
        user_id=m.user_id,
        client_record_id=m.client_record_id,
        recorded_at=m.recorded_at,
        heart_rate_bpm=m.heart_rate_bpm,
        spo2_percent=m.spo2_percent,
        systolic_bp=m.systolic_bp,
        diastolic_bp=m.diastolic_bp,
        step_count=m.step_count,
        stress_score=m.stress_score,
        sleep_duration_hrs=m.sleep_duration_hrs,
        ecg_rhythm_flag=m.ecg_rhythm_flag,
        device_source=m.device_source,
        watch_brand=m.watch_brand,
        battery_percent=m.battery_percent,
        is_artifact_filtered=m.is_artifact_filtered,
        is_demo_data=m.is_demo_data,
    )


def _post_ingest_pipeline(db: Session, user_id: str) -> dict:
    compute_user_baselines(db, user_id)
    assessment = evaluate_user_risk(db, user_id)
    if assessment.risk_level in ("MODERATE_UNFIT", "HIGH_EMERGENCY"):
        severity = "HIGH" if assessment.risk_level == "HIGH_EMERGENCY" else "MODERATE"
        create_and_dispatch_alert(
            db=db,
            user_id=user_id,
            alert_type="RISK",
            risk_severity=severity,
            message=assessment.explanation_text,
            assessment_id=assessment.id,
            bypass_cooldown=assessment.spo2_critical_flag,
        )
    return {"risk_level": assessment.risk_level, "spo2_critical_flag": assessment.spo2_critical_flag}


@router.post("/sync")
def sync_wearable_batch(
    payload: TelemetryBatchIn,
    current_user: User = Depends(require_primary_user),
    db: Session = Depends(get_db),
):
    summary = upsert_telemetry_batch(db, current_user.id, payload.records)
    risk_summary = _post_ingest_pipeline(db, current_user.id)
    return {**summary, **risk_summary}


@router.post("/google-fit/sync")
async def sync_google_fit(
    payload: GoogleFitSyncIn,
    current_user: User = Depends(require_primary_user),
    db: Session = Depends(get_db),
):
    try:
        summary = await sync_from_google_fit_api(db, current_user.id, payload.access_token, payload.days)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    risk_summary = _post_ingest_pipeline(db, current_user.id)
    return {**summary, **risk_summary}


@router.post("/blood-pressure", response_model=TelemetryRecordOut, status_code=status.HTTP_201_CREATED)
def log_manual_blood_pressure(
    payload: ManualBloodPressureIn,
    current_user: User = Depends(require_primary_user),
    db: Session = Depends(get_db),
):
    now = payload.recorded_at or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    rec = TelemetryRecordIn(
        client_record_id=f"manual_bp_{current_user.id}_{now.strftime('%Y%m%d%H%M%S%f')}",
        recorded_at=now,
        systolic_bp=payload.systolic_bp,
        diastolic_bp=payload.diastolic_bp,
        device_source=payload.device_source,
        watch_brand="Home BP Cuff",
        is_demo_data=False,
    )
    upsert_telemetry_batch(db, current_user.id, [rec])
    saved = (
        db.query(HealthMeasurement)
        .filter(HealthMeasurement.user_id == current_user.id, HealthMeasurement.client_record_id == rec.client_record_id)
        .first()
    )
    return _to_out(saved)


@router.get("/latest")
def get_latest_metrics(
    user_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target_id = user_id or current_user.id
    authorize_health_read(target_id, current_user, db)

    rows = (
        db.query(HealthMeasurement)
        .filter(HealthMeasurement.user_id == target_id, HealthMeasurement.is_artifact_filtered.is_(False))
        .order_by(HealthMeasurement.recorded_at.desc())
        .limit(60)
        .all()
    )

    def _latest_and_prev(attr: str):
        vals = [(getattr(r, attr), r.recorded_at, r.is_demo_data) for r in rows if getattr(r, attr) is not None]
        if not vals:
            return {"value": None, "previous": None, "recorded_at": None, "is_demo_data": False}
        return {
            "value": vals[0][0],
            "previous": vals[1][0] if len(vals) > 1 else None,
            "recorded_at": vals[0][1],
            "is_demo_data": vals[0][2],
        }

    # Blood pressure pair
    bp_rows = [(r.systolic_bp, r.diastolic_bp, r.recorded_at, r.device_source) for r in rows if r.systolic_bp is not None and r.diastolic_bp is not None]
    bp_out = {
        "systolic": bp_rows[0][0] if bp_rows else None,
        "diastolic": bp_rows[0][1] if bp_rows else None,
        "previous_systolic": bp_rows[1][0] if len(bp_rows) > 1 else None,
        "previous_diastolic": bp_rows[1][1] if len(bp_rows) > 1 else None,
        "recorded_at": bp_rows[0][2] if bp_rows else None,
        "source": bp_rows[0][3] if bp_rows else None,
    }

    ecg_rows = [(r.ecg_rhythm_flag, r.recorded_at) for r in rows if r.ecg_rhythm_flag]
    return {
        "user_id": target_id,
        "heart_rate": _latest_and_prev("heart_rate_bpm"),
        "spo2": _latest_and_prev("spo2_percent"),
        "blood_pressure": bp_out,
        "steps": _latest_and_prev("step_count"),
        "stress": _latest_and_prev("stress_score"),
        "sleep": _latest_and_prev("sleep_duration_hrs"),
        "ecg": {"flag": ecg_rows[0][0], "recorded_at": ecg_rows[0][1]} if ecg_rows else None,
    }


@router.get("/history", response_model=List[TelemetryRecordOut])
def get_telemetry_history(
    user_id: Optional[str] = Query(None),
    horizon: Literal["daily", "weekly", "monthly"] = Query("weekly"),
    limit: int = Query(100, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target_id = user_id or current_user.id
    authorize_health_read(target_id, current_user, db)

    days = 1 if horizon == "daily" else (7 if horizon == "weekly" else 30)
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    rows = (
        db.query(HealthMeasurement)
        .filter(
            HealthMeasurement.user_id == target_id,
            HealthMeasurement.recorded_at >= cutoff,
            HealthMeasurement.is_artifact_filtered.is_(False),
        )
        .order_by(HealthMeasurement.recorded_at.asc())
        .limit(limit)
        .all()
    )
    return [_to_out(r) for r in rows]


@router.get("/sync-status", response_model=SyncStatusOut)
def sync_status(
    user_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target_id = user_id or current_user.id
    authorize_health_read(target_id, current_user, db)
    return SyncStatusOut(**get_sync_status(db, target_id))
