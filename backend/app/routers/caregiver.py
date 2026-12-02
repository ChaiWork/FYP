import secrets
from datetime import datetime, timedelta, timezone
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import CaregiverLink, User
from app.schemas import CaregiverLinkResponse, PairingCodeResponse, RedeemPairingRequest
from app.security.rbac import get_current_user, require_primary_user
from app.utils.audit import record_audit_event

router = APIRouter(prefix="/api/v1/caregiver", tags=["Caregiver Access"])


@router.post("/invite", response_model=PairingCodeResponse, status_code=status.HTTP_201_CREATED)
def generate_pairing_code(
    current_user: User = Depends(require_primary_user),
    db: Session = Depends(get_db),
):
    code = secrets.token_hex(4).upper()
    expires_at = datetime.now(timezone.utc) + timedelta(hours=24)
    link = CaregiverLink(
        primary_user_id=current_user.id,
        pairing_code=code,
        expires_at=expires_at,
        permission="VIEW_ONLY",
        is_active=True,
    )
    db.add(link)
    db.commit()
    db.refresh(link)

    record_audit_event(db, "CAREGIVER_INVITE_CREATED", actor_id=current_user.id)
    return PairingCodeResponse(link_id=link.id, pairing_code=link.pairing_code, expires_at=link.expires_at)


@router.post("/link", response_model=CaregiverLinkResponse)
def redeem_pairing_code(
    payload: RedeemPairingRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role != "CAREGIVER":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only caregivers may redeem pairing codes")

    code = payload.pairing_code.strip().upper()
    link = db.query(CaregiverLink).filter(CaregiverLink.pairing_code == code, CaregiverLink.is_active.is_(True)).first()
    if not link:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invalid or revoked pairing code")

    exp = link.expires_at if link.expires_at.tzinfo else link.expires_at.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Pairing code has expired")

    if link.caregiver_id and link.caregiver_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Pairing code already claimed")

    link.caregiver_id = current_user.id
    link.permission = "VIEW_ONLY"
    db.commit()
    db.refresh(link)

    primary = db.query(User).filter(User.id == link.primary_user_id).first()
    record_audit_event(db, "CAREGIVER_LINKED", actor_id=current_user.id, metadata={"link_id": link.id})

    return CaregiverLinkResponse(
        id=link.id,
        primary_user_id=link.primary_user_id,
        primary_user_name=primary.full_name if primary else None,
        caregiver_id=link.caregiver_id,
        caregiver_name=current_user.full_name,
        caregiver_email=current_user.email,
        pairing_code=link.pairing_code,
        expires_at=link.expires_at,
        permission=link.permission,
        is_active=link.is_active,
        created_at=link.created_at,
        revoked_at=link.revoked_at,
    )


@router.get("/links", response_model=List[CaregiverLinkResponse])
def list_links(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.role == "PRIMARY":
        rows = db.query(CaregiverLink).filter(CaregiverLink.primary_user_id == current_user.id).all()
    elif current_user.role == "CAREGIVER":
        rows = (
            db.query(CaregiverLink)
            .filter(CaregiverLink.caregiver_id == current_user.id, CaregiverLink.is_active.is_(True))
            .all()
        )
    else:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admins cannot view caregiver health links")

    out: List[CaregiverLinkResponse] = []
    for link in rows:
        primary = db.query(User).filter(User.id == link.primary_user_id).first()
        cg = db.query(User).filter(User.id == link.caregiver_id).first() if link.caregiver_id else None
        out.append(
            CaregiverLinkResponse(
                id=link.id,
                primary_user_id=link.primary_user_id,
                primary_user_name=primary.full_name if primary else None,
                caregiver_id=link.caregiver_id,
                caregiver_name=cg.full_name if cg else None,
                caregiver_email=cg.email if cg else None,
                pairing_code=link.pairing_code,
                expires_at=link.expires_at,
                permission=link.permission,
                is_active=link.is_active,
                created_at=link.created_at,
                revoked_at=link.revoked_at,
            )
        )
    return out


@router.delete("/links/{link_id}")
def revoke_caregiver_link(
    link_id: str,
    current_user: User = Depends(require_primary_user),
    db: Session = Depends(get_db),
):
    link = (
        db.query(CaregiverLink)
        .filter(CaregiverLink.id == link_id, CaregiverLink.primary_user_id == current_user.id)
        .first()
    )
    if not link:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Caregiver link not found")

    link.is_active = False
    link.revoked_at = datetime.now(timezone.utc)
    db.commit()
    record_audit_event(db, "CAREGIVER_REVOKED", actor_id=current_user.id, metadata={"link_id": link.id})
    return {"message": "Caregiver access revoked immediately", "link_id": link.id}
