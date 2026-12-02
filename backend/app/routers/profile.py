from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import HealthProfile, User
from app.schemas import HealthProfileResponse, HealthProfileUpdate
from app.security.encryption import decrypt_field, encrypt_field
from app.security.rbac import authorize_health_read, get_current_user, require_primary_user
from app.utils.audit import record_audit_event

router = APIRouter(prefix="/api/v1/profile", tags=["Health Profile"])


@router.get("", response_model=HealthProfileResponse)
def get_health_profile(
    user_id: str | None = Query(None, description="Target primary user ID (for authorized caregivers)"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target_id = user_id or current_user.id
    authorize_health_read(target_id, current_user, db)

    profile = db.query(HealthProfile).filter(HealthProfile.user_id == target_id).first()
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Health profile not yet configured")

    return HealthProfileResponse(
        user_id=profile.user_id,
        age=int(decrypt_field(profile.age_encrypted)),
        sex=decrypt_field(profile.sex_encrypted),
        chronic_condition=profile.chronic_condition,
        documented_respiratory_baseline=profile.documented_respiratory_baseline,
        emergency_contact=decrypt_field(profile.emergency_contact_encrypted),
        updated_at=profile.updated_at,
    )


@router.put("", response_model=HealthProfileResponse)
def upsert_health_profile(
    payload: HealthProfileUpdate,
    current_user: User = Depends(require_primary_user),
    db: Session = Depends(get_db),
):
    profile = db.query(HealthProfile).filter(HealthProfile.user_id == current_user.id).first()
    now = datetime.now(timezone.utc)
    if not profile:
        profile = HealthProfile(
            user_id=current_user.id,
            age_encrypted=encrypt_field(str(payload.age)),
            sex_encrypted=encrypt_field(payload.sex),
            chronic_condition=payload.chronic_condition,
            documented_respiratory_baseline=payload.documented_respiratory_baseline,
            emergency_contact_encrypted=encrypt_field(payload.emergency_contact.strip()),
            updated_at=now,
        )
        db.add(profile)
    else:
        profile.age_encrypted = encrypt_field(str(payload.age))
        profile.sex_encrypted = encrypt_field(payload.sex)
        profile.chronic_condition = payload.chronic_condition
        profile.documented_respiratory_baseline = payload.documented_respiratory_baseline
        profile.emergency_contact_encrypted = encrypt_field(payload.emergency_contact.strip())
        profile.updated_at = now

    db.commit()
    db.refresh(profile)
    record_audit_event(db, "HEALTH_PROFILE_UPDATED", actor_id=current_user.id)

    return HealthProfileResponse(
        user_id=profile.user_id,
        age=payload.age,
        sex=payload.sex,
        chronic_condition=profile.chronic_condition,
        documented_respiratory_baseline=profile.documented_respiratory_baseline,
        emergency_contact=payload.emergency_contact.strip(),
        updated_at=profile.updated_at,
    )
