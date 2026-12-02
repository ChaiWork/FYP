from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import CaregiverLink, User
from app.security.auth import decode_token

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or not credentials.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")

    payload = decode_token(credentials.credentials)
    if not payload or payload.get("type") != "access":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired access token")

    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    if user.account_status != "ACTIVE":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Account is {user.account_status.lower()}")
    return user


def require_primary_user(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "PRIMARY":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only primary monitored users may perform this action",
        )
    return current_user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="System Administrator privileges required",
        )
    return current_user


def authorize_health_read(target_user_id: str, current_user: User, db: Session) -> User:
    """
    Strictly enforces CareBeacon RBAC:
    - ADMIN is NEVER allowed to read individual patient health records (403).
    - PRIMARY may only read their own records.
    - CAREGIVER may only read records of a PRIMARY user with an active VIEW_ONLY CaregiverLink.
    """
    if current_user.role == "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="System Administrators are prohibited from accessing individual health data",
        )

    if current_user.role == "PRIMARY":
        if current_user.id != target_user_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to another user's records")
        return current_user

    if current_user.role == "CAREGIVER":
        link = (
            db.query(CaregiverLink)
            .filter(
                CaregiverLink.primary_user_id == target_user_id,
                CaregiverLink.caregiver_id == current_user.id,
                CaregiverLink.is_active.is_(True),
            )
            .first()
        )
        if not link:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No active caregiver authorization for this user",
            )
        target = db.query(User).filter(User.id == target_user_id).first()
        if not target:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Monitored user not found")
        return target

    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized role")


def authorize_alert_response(target_user_id: str, current_user: User, db: Session) -> None:
    """Explicit exception to caregiver read-only rule: Seeking Help / Ignore responses."""
    authorize_health_read(target_user_id, current_user, db)
