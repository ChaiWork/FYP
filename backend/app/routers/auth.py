import secrets
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import PasswordResetToken, RefreshToken, User
from app.schemas import (
    DisclaimerAckRequest,
    ForgotPasswordRequest,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserResponse,
)
from app.security.auth import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.security.rbac import get_current_user
from app.utils.audit import record_audit_event

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


def _user_out(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        role=user.role,
        account_status=user.account_status,
        non_mda_disclaimer_ack=user.non_mda_disclaimer_ack,
        non_mda_ack_at=user.non_mda_ack_at,
        ai_disclaimer_ack=user.ai_disclaimer_ack,
        ai_ack_at=user.ai_ack_at,
        created_at=user.created_at,
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered")

    user = User(
        full_name=payload.full_name.strip(),
        email=payload.email.lower().strip(),
        password_hash=hash_password(payload.password),
        role=payload.role,
        account_status="ACTIVE",
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    access_token = create_access_token(user.id, user.role)
    refresh_token, jti, exp = create_refresh_token(user.id, user.role)
    db.add(RefreshToken(user_id=user.id, token_jti=jti, expires_at=exp))
    db.commit()

    record_audit_event(db, "USER_REGISTERED", actor_id=user.id, metadata={"role": user.role})
    return TokenResponse(access_token=access_token, refresh_token=refresh_token, user=_user_out(user))


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        record_audit_event(db, "LOGIN_FAILED", metadata={"email_domain": payload.email.split("@")[-1]})
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    if user.account_status != "ACTIVE":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Account is {user.account_status.lower()}")

    access_token = create_access_token(user.id, user.role)
    refresh_token, jti, exp = create_refresh_token(user.id, user.role)
    db.add(RefreshToken(user_id=user.id, token_jti=jti, expires_at=exp))
    db.commit()

    record_audit_event(db, "USER_LOGIN", actor_id=user.id, metadata={"role": user.role})
    return TokenResponse(access_token=access_token, refresh_token=refresh_token, user=_user_out(user))


@router.post("/refresh", response_model=TokenResponse)
def refresh_tokens(payload: RefreshRequest, db: Session = Depends(get_db)):
    decoded = decode_token(payload.refresh_token)
    if not decoded or decoded.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    jti = decoded.get("jti")
    stored = db.query(RefreshToken).filter(RefreshToken.token_jti == jti).first()
    if not stored or stored.revoked:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token has been revoked")

    user = db.query(User).filter(User.id == stored.user_id).first()
    if not user or user.account_status != "ACTIVE":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User unavailable")

    stored.revoked = True
    new_access = create_access_token(user.id, user.role)
    new_refresh, new_jti, new_exp = create_refresh_token(user.id, user.role)
    db.add(RefreshToken(user_id=user.id, token_jti=new_jti, expires_at=new_exp))
    db.commit()

    return TokenResponse(access_token=new_access, refresh_token=new_refresh, user=_user_out(user))


@router.post("/logout")
def logout(payload: RefreshRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    decoded = decode_token(payload.refresh_token)
    if decoded and decoded.get("jti"):
        stored = db.query(RefreshToken).filter(RefreshToken.token_jti == decoded["jti"]).first()
        if stored and stored.user_id == current_user.id:
            stored.revoked = True
            db.commit()
    record_audit_event(db, "USER_LOGOUT", actor_id=current_user.id)
    return {"message": "Logged out successfully"}


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if not user:
        return {"message": "If an account with that email exists, a reset code has been generated."}
    code = secrets.token_hex(4).upper()
    db.add(
        PasswordResetToken(
            user_id=user.id,
            reset_code=code,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
        )
    )
    db.commit()
    record_audit_event(db, "PASSWORD_RESET_REQUESTED", actor_id=user.id)
    return {
        "message": "Password reset code generated (valid for 30 minutes).",
        "demo_reset_code": code,
    }


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    token = (
        db.query(PasswordResetToken)
        .filter(PasswordResetToken.reset_code == payload.reset_code.strip().upper(), PasswordResetToken.used.is_(False))
        .first()
    )
    if not token:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or already used reset code")
    exp = token.expires_at if token.expires_at.tzinfo else token.expires_at.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Reset code has expired")

    user = db.query(User).filter(User.id == token.user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    user.password_hash = hash_password(payload.new_password)
    token.used = True
    db.commit()
    record_audit_event(db, "PASSWORD_RESET_COMPLETED", actor_id=user.id)
    return {"message": "Password updated successfully"}


@router.post("/acknowledge-disclaimers", response_model=UserResponse)
def acknowledge_disclaimers(
    payload: DisclaimerAckRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    if payload.non_mda_disclaimer_ack:
        current_user.non_mda_disclaimer_ack = True
        current_user.non_mda_ack_at = now
    if payload.ai_disclaimer_ack:
        current_user.ai_disclaimer_ack = True
        current_user.ai_ack_at = now
    db.commit()
    db.refresh(current_user)
    record_audit_event(db, "DISCLAIMERS_ACKNOWLEDGED", actor_id=current_user.id)
    return _user_out(current_user)


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return _user_out(current_user)
