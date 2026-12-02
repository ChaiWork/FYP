from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.security.rbac import require_primary_user
from app.services.seed_service import seed_demo_environment, trigger_demo_scenario

router = APIRouter(prefix="/api/v1/demo", tags=["Academic Demo & Sample Data"])


@router.post("/seed")
def seed_demo(db: Session = Depends(get_db)):
    """Seeds demo accounts and 30 days of clearly labelled sample data."""
    return seed_demo_environment(db)


@router.post("/scenario/{scenario}")
def run_demo_scenario(
    scenario: Literal["A", "B", "C", "a", "b", "c"],
    current_user: User = Depends(require_primary_user),
    db: Session = Depends(get_db),
):
    """
    Triggers Scenario A (Low/Fit), Scenario B (Moderate/Unfit), or Scenario C (High/Emergency SpO2 < 95%).
    All generated records are flagged is_demo_data=True.
    """
    try:
        return trigger_demo_scenario(db, current_user.id, scenario)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
