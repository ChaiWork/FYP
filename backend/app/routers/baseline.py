from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.schemas import BaselineOut
from app.security.rbac import authorize_health_read, get_current_user, require_primary_user
from app.services.baseline_service import compute_user_baselines, get_baselines_map

router = APIRouter(prefix="/api/v1/baseline", tags=["Personal Baseline"])


def _to_out(b) -> BaselineOut:
    return BaselineOut(
        metric=b.metric,
        rolling_window_days=b.rolling_window_days,
        mean=b.mean,
        median=b.median,
        std_dev=b.std_dev,
        sample_count=b.sample_count,
        distinct_days=b.distinct_days,
        status=b.status,
        last_recalibrated_at=b.last_recalibrated_at,
        updated_at=b.updated_at,
    )


@router.get("", response_model=List[BaselineOut])
def get_current_baseline(
    user_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target_id = user_id or current_user.id
    authorize_health_read(target_id, current_user, db)
    bmap = get_baselines_map(db, target_id)
    return [_to_out(b) for b in bmap.values()]


@router.post("/recalculate", response_model=List[BaselineOut])
def recalculate_baseline(
    current_user: User = Depends(require_primary_user),
    db: Session = Depends(get_db),
):
    rows = compute_user_baselines(db, current_user.id, exclude_transient_illness=False)
    return [_to_out(b) for b in rows]


@router.post("/recalibrate-recovery", response_model=List[BaselineOut])
def recalibrate_after_illness(
    current_user: User = Depends(require_primary_user),
    db: Session = Depends(get_db),
):
    rows = compute_user_baselines(db, current_user.id, exclude_transient_illness=True)
    return [_to_out(b) for b in rows]
