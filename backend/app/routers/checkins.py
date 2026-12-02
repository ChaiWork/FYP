import json
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from app.ai.guardrails import detect_red_flag_symptoms
from app.ai.vector_store import index_health_document
from app.database import get_db
from app.models import SymptomMoodCheckIn, User
from app.notifications.alert_manager import create_and_dispatch_alert
from app.schemas import CheckInCreate, CheckInOut
from app.security.rbac import authorize_health_read, get_current_user, require_primary_user

router = APIRouter(prefix="/api/v1/checkins", tags=["Mood & Symptom Check-Ins"])


@router.post("", response_model=CheckInOut, status_code=status.HTTP_201_CREATED)
def create_checkin(
    payload: CheckInCreate,
    current_user: User = Depends(require_primary_user),
    db: Session = Depends(get_db),
):
    combined = " ".join(payload.symptom_tags) + " " + (payload.free_text_note or "")
    has_red_flag, advisory = detect_red_flag_symptoms(combined)

    row = SymptomMoodCheckIn(
        user_id=current_user.id,
        mood_tag=payload.mood_tag,
        symptom_tags_json=json.dumps(payload.symptom_tags),
        free_text_note=payload.free_text_note,
        has_red_flag_symptom=has_red_flag,
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    summary_txt = (
        f"Mood/symptom check-in on {row.logged_at.strftime('%Y-%m-%d')}: "
        f"mood={payload.mood_tag or 'none'}, symptoms={', '.join(payload.symptom_tags) or 'none'}, "
        f"note={payload.free_text_note or 'none'}"
    )
    index_health_document(db, current_user.id, summary_txt, source_type="mood_checkin")

    if has_red_flag:
        create_and_dispatch_alert(
            db=db,
            user_id=current_user.id,
            alert_type="RED_FLAG",
            risk_severity="URGENT",
            message=f"Urgent red-flag symptom logged in check-in: {combined.strip()[:140]}",
            bypass_cooldown=True,
        )

    return CheckInOut(
        id=row.id,
        user_id=row.user_id,
        mood_tag=row.mood_tag,
        symptom_tags=payload.symptom_tags,
        free_text_note=row.free_text_note,
        has_red_flag_symptom=row.has_red_flag_symptom,
        logged_at=row.logged_at,
        emergency_advisory=advisory if has_red_flag else None,
    )


@router.get("", response_model=List[CheckInOut])
def list_checkins(
    user_id: Optional[str] = Query(None),
    limit: int = Query(30, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target_id = user_id or current_user.id
    authorize_health_read(target_id, current_user, db)

    rows = (
        db.query(SymptomMoodCheckIn)
        .filter(SymptomMoodCheckIn.user_id == target_id)
        .order_by(SymptomMoodCheckIn.logged_at.desc())
        .limit(limit)
        .all()
    )
    return [
        CheckInOut(
            id=r.id,
            user_id=r.user_id,
            mood_tag=r.mood_tag,
            symptom_tags=json.loads(r.symptom_tags_json or "[]"),
            free_text_note=r.free_text_note,
            has_red_flag_symptom=r.has_red_flag_symptom,
            logged_at=r.logged_at,
            emergency_advisory=None,
        )
        for r in rows
    ]
