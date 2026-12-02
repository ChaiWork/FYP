from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import AlertLog, DeviceFcmToken, User
from app.notifications.alert_manager import create_and_dispatch_alert, record_alert_response
from app.schemas import AlertOut, AlertResponseIn, FcmTokenIn
from app.security.rbac import authorize_alert_response, authorize_health_read, get_current_user
from app.services.telemetry_service import get_sync_status
from app.utils.audit import record_audit_event

router = APIRouter(prefix="/api/v1/alerts", tags=["Alerts & Notifications"])


def _to_out(a: AlertLog) -> AlertOut:
    return AlertOut(
        id=a.id,
        user_id=a.user_id,
        assessment_id=a.assessment_id,
        alert_type=a.alert_type,
        risk_severity=a.risk_severity,
        message=a.message,
        status=a.status,
        response_type=a.response_type,
        responded_by_actor_id=a.responded_by_actor_id,
        responded_at=a.responded_at,
        consecutive_ignore_count=a.consecutive_ignore_count,
        escalation_required=a.escalation_required,
        created_at=a.created_at,
    )


@router.get("", response_model=List[AlertOut])
def list_alerts(
    user_id: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target_id = user_id or current_user.id
    authorize_health_read(target_id, current_user, db)

    rows = (
        db.query(AlertLog)
        .filter(AlertLog.user_id == target_id)
        .order_by(AlertLog.created_at.desc())
        .limit(limit)
        .all()
    )
    return [_to_out(a) for a in rows]


@router.patch("/{alert_id}/respond", response_model=AlertOut)
def respond_to_alert(
    alert_id: str,
    payload: AlertResponseIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    alert = db.query(AlertLog).filter(AlertLog.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found")

    authorize_alert_response(alert.user_id, current_user, db)
    updated = record_alert_response(db, alert, current_user.id, payload.response_type)
    record_audit_event(
        db,
        "ALERT_RESPONSE_RECORDED",
        actor_id=current_user.id,
        metadata={"alert_id": alert.id, "response": payload.response_type},
    )
    return _to_out(updated)


@router.post("/fcm-token")
def register_fcm_token(
    payload: FcmTokenIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = (
        db.query(DeviceFcmToken)
        .filter(DeviceFcmToken.user_id == current_user.id, DeviceFcmToken.fcm_token == payload.fcm_token)
        .first()
    )
    if not existing:
        db.add(DeviceFcmToken(user_id=current_user.id, fcm_token=payload.fcm_token, platform=payload.platform))
        db.commit()
    return {"message": "FCM token registered"}


@router.post("/check-stale")
def check_stale_wearable_data(
    user_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target_id = user_id or current_user.id
    authorize_health_read(target_id, current_user, db)

    sync = get_sync_status(db, target_id)
    if sync["is_stale"]:
        alert = create_and_dispatch_alert(
            db=db,
            user_id=target_id,
            alert_type="STALE_DATA",
            risk_severity="MODERATE",
            message=(
                "Wearable data has not synced recently. Please check smartwatch battery, Bluetooth, "
                "and Android Health Connect permissions."
            ),
        )
        return {"stale": True, "alert_id": alert.id}
    return {"stale": False, "alert_id": None}
