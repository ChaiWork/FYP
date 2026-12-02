from datetime import datetime, timedelta, timezone
from typing import List, Optional
from sqlalchemy.orm import Session
from app.config import get_settings
from app.models import AlertLog, CaregiverLink, DeviceFcmToken, RiskAssessment
from app.notifications.fcm import send_fcm_push

SEVERITY_RANK = {"LOW": 1, "MODERATE": 2, "HIGH": 3, "URGENT": 4}


def _collect_recipient_tokens(db: Session, primary_user_id: str) -> List[str]:
    caregiver_ids = [
        link.caregiver_id
        for link in db.query(CaregiverLink)
        .filter(
            CaregiverLink.primary_user_id == primary_user_id,
            CaregiverLink.is_active.is_(True),
            CaregiverLink.caregiver_id.isnot(None),
        )
        .all()
    ]
    user_ids = [primary_user_id] + caregiver_ids
    tokens = [
        t.fcm_token
        for t in db.query(DeviceFcmToken).filter(DeviceFcmToken.user_id.in_(user_ids)).all()
    ]
    return list(dict.fromkeys(tokens))


def create_and_dispatch_alert(
    db: Session,
    user_id: str,
    alert_type: str,
    risk_severity: str,
    message: str,
    assessment_id: Optional[str] = None,
    bypass_cooldown: bool = False,
) -> AlertLog:
    """
    Creates an AlertLog entry and dispatches FCM notifications with cooldown suppression.
    Cooldown is bypassed if risk severity escalates or an urgent override (SpO2 < 95% / RED_FLAG) occurs.
    """
    settings = get_settings()
    now = datetime.now(timezone.utc)
    cooldown_cutoff = now - timedelta(minutes=settings.ALERT_COOLDOWN_MINUTES)

    recent_same = (
        db.query(AlertLog)
        .filter(
            AlertLog.user_id == user_id,
            AlertLog.alert_type == alert_type,
            AlertLog.created_at >= cooldown_cutoff,
            AlertLog.status != "SUPPRESSED",
        )
        .order_by(AlertLog.created_at.desc())
        .first()
    )

    suppressed = False
    if recent_same and not bypass_cooldown:
        prev_rank = SEVERITY_RANK.get(recent_same.risk_severity, 1)
        curr_rank = SEVERITY_RANK.get(risk_severity, 1)
        if curr_rank <= prev_rank:
            suppressed = True

    alert = AlertLog(
        user_id=user_id,
        assessment_id=assessment_id,
        alert_type=alert_type,
        risk_severity=risk_severity,
        message=message,
        status="SUPPRESSED" if suppressed else "PENDING",
        response_type="PENDING",
        created_at=now,
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)

    if not suppressed:
        tokens = _collect_recipient_tokens(db, user_id)
        title = f"CareBeacon {risk_severity.title()} Alert"
        send_fcm_push(
            tokens=tokens,
            title=title,
            body=message[:180],
            data={"alert_id": alert.id, "alert_type": alert_type, "severity": risk_severity},
        )

    return alert


def record_alert_response(
    db: Session,
    alert: AlertLog,
    actor_id: str,
    response_type: str,
) -> AlertLog:
    """
    Records Seeking Help or Ignore. Tracks consecutive Ignore responses and triggers
    prominent clinic-intervention escalation when repeated ignores occur alongside Moderate/High risk.
    """
    settings = get_settings()
    now = datetime.now(timezone.utc)

    alert.response_type = response_type
    alert.status = "RESPONDED"
    alert.responded_by_actor_id = actor_id
    alert.responded_at = now

    if response_type == "IGNORE":
        # Count consecutive recent IGNORE responses for this primary user
        recent_alerts = (
            db.query(AlertLog)
            .filter(AlertLog.user_id == alert.user_id, AlertLog.id != alert.id)
            .order_by(AlertLog.created_at.desc())
            .limit(10)
            .all()
        )
        consec = 1
        for prev in recent_alerts:
            if prev.response_type == "IGNORE":
                consec += 1
            elif prev.response_type == "SEEKING_HELP":
                break
        alert.consecutive_ignore_count = consec

        latest_risk = (
            db.query(RiskAssessment)
            .filter(RiskAssessment.user_id == alert.user_id)
            .order_by(RiskAssessment.evaluated_at.desc())
            .first()
        )
        is_elevated = (
            alert.risk_severity in ("MODERATE", "HIGH", "URGENT")
            or (latest_risk is not None and latest_risk.risk_level in ("MODERATE_UNFIT", "HIGH_EMERGENCY"))
        )
        if consec >= settings.ALERT_REPEATED_IGNORE_THRESHOLD and is_elevated:
            alert.escalation_required = True
    else:
        alert.consecutive_ignore_count = 0
        alert.escalation_required = False

    db.commit()
    db.refresh(alert)
    return alert
