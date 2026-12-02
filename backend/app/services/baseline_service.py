from datetime import datetime, timedelta, timezone
from typing import Dict, List
import numpy as np
from sqlalchemy.orm import Session
from app.config import get_settings
from app.models import HealthMeasurement, PersonalBaseline

TRACKED_METRICS = {
    "heart_rate": "heart_rate_bpm",
    "spo2": "spo2_percent",
    "steps": "step_count",
    "stress": "stress_score",
    "sleep": "sleep_duration_hrs",
}


def compute_user_baselines(db: Session, user_id: str, exclude_transient_illness: bool = False) -> List[PersonalBaseline]:
    """
    Computes rolling 30-day mean, median, and std_dev for each wearable metric.
    - Separates resting HR from active high-step intervals when step_count is high.
    - Reports BUILDING_PERSONAL_BASELINE when fewer than RISK_BASELINE_MIN_DAYS (7) distinct days exist.
    - When exclude_transient_illness=True (post-illness recalibration), down-weights/excludes
      early transient outlier episodes (|z| > 2.5) once recent 3-day readings have normalized.
    """
    settings = get_settings()
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=settings.RISK_ROLLING_WINDOW_DAYS)

    rows = (
        db.query(HealthMeasurement)
        .filter(
            HealthMeasurement.user_id == user_id,
            HealthMeasurement.recorded_at >= cutoff,
            HealthMeasurement.is_artifact_filtered.is_(False),
        )
        .order_by(HealthMeasurement.recorded_at.asc())
        .all()
    )

    results: List[PersonalBaseline] = []
    for metric_name, attr_name in TRACKED_METRICS.items():
        points = []
        for r in rows:
            val = getattr(r, attr_name)
            if val is None:
                continue
            # Separate resting HR from high-activity bursts
            if metric_name == "heart_rate" and r.step_count is not None and r.step_count > 12000 and val > 105:
                continue
            rec_dt = r.recorded_at if r.recorded_at.tzinfo else r.recorded_at.replace(tzinfo=timezone.utc)
            points.append((rec_dt, float(val)))

        distinct_days = len({dt.date() for dt, _ in points})
        values = np.array([v for _, v in points], dtype=float)

        recalibrated_at = None
        if exclude_transient_illness and len(values) >= 7:
            med = float(np.median(values))
            mad = float(np.median(np.abs(values - med))) or 1.0
            robust_std = 1.4826 * mad
            # Check if the most recent 3 readings returned close to median while earlier ones spiked
            recent_vals = values[-3:]
            if np.all(np.abs(recent_vals - med) <= 2.0 * robust_std):
                mask = np.abs(values - med) <= 2.5 * robust_std
                if np.sum(mask) >= 5:
                    values = values[mask]
                    recalibrated_at = now

        status = "READY" if distinct_days >= settings.RISK_BASELINE_MIN_DAYS else "BUILDING_PERSONAL_BASELINE"
        mean_v = round(float(np.mean(values)), 2) if len(values) > 0 else None
        median_v = round(float(np.median(values)), 2) if len(values) > 0 else None
        std_v = round(float(np.std(values, ddof=1)), 2) if len(values) > 1 else (0.0 if len(values) == 1 else None)

        existing = (
            db.query(PersonalBaseline)
            .filter(PersonalBaseline.user_id == user_id, PersonalBaseline.metric == metric_name)
            .first()
        )
        if not existing:
            existing = PersonalBaseline(
                user_id=user_id,
                metric=metric_name,
                rolling_window_days=settings.RISK_ROLLING_WINDOW_DAYS,
            )
            db.add(existing)

        existing.mean = mean_v
        existing.median = median_v
        existing.std_dev = std_v
        existing.sample_count = int(len(values))
        existing.distinct_days = distinct_days
        existing.status = status
        if recalibrated_at:
            existing.last_recalibrated_at = recalibrated_at
        existing.updated_at = now
        results.append(existing)

    db.commit()
    for b in results:
        db.refresh(b)
    return results


def get_baselines_map(db: Session, user_id: str) -> Dict[str, PersonalBaseline]:
    rows = db.query(PersonalBaseline).filter(PersonalBaseline.user_id == user_id).all()
    if not rows:
        rows = compute_user_baselines(db, user_id)
    return {r.metric: r for r in rows}
