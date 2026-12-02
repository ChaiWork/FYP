from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple
import numpy as np
from sklearn.ensemble import IsolationForest
from sqlalchemy.orm import Session
from app.config import get_settings
from app.models import AlertLog, HealthMeasurement, HealthProfile, PersonalBaseline, RiskAssessment
from app.services.baseline_service import get_baselines_map

# Clinically validated project reference ranges (from PROJECT_DESIGN_303808.pdf)
REF_HR_LOW, REF_HR_HIGH = 60.0, 90.0
REF_SPO2_LOW, REF_SPO2_HIGH = 95.0, 100.0
REF_SLEEP_LOW, REF_SLEEP_HIGH = 6.0, 9.0
REF_STRESS_HIGH = 75.0  # Provisional upper wellness caution within 0-100 scale


def evaluate_user_risk(db: Session, user_id: str) -> RiskAssessment:
    """
    Evaluates multi-indicator health measurements against:
    1. Rolling 30-day PersonalBaseline
    2. Clinically guided project reference ranges (HR 60-90, SpO2 95-100, Sleep 6-9h, Stress 0-100)
    3. Anomaly persistence duration (hours) & 24h daily alert frequency
    4. Scikit-learn IsolationForest multi-parameter anomaly scoring
    5. Deterministic clinical safety override: SpO2 < 95% -> immediate HIGH_EMERGENCY
       (unless documented_respiratory_baseline=True in HealthProfile).
    """
    settings = get_settings()
    now = datetime.now(timezone.utc)

    profile = db.query(HealthProfile).filter(HealthProfile.user_id == user_id).first()
    has_resp_baseline = bool(profile and profile.documented_respiratory_baseline)

    recent_rows = (
        db.query(HealthMeasurement)
        .filter(
            HealthMeasurement.user_id == user_id,
            HealthMeasurement.is_artifact_filtered.is_(False),
        )
        .order_by(HealthMeasurement.recorded_at.desc())
        .limit(60)
        .all()
    )

    if not recent_rows:
        assessment = RiskAssessment(
            user_id=user_id,
            risk_level="LOW_FIT",
            triggering_metrics_json="[]",
            anomaly_duration_hrs=0.0,
            daily_alert_count=0,
            spo2_critical_flag=False,
            ml_anomaly_score=0.0,
            explanation_text="No wearable measurements are available yet. Connect Health Connect or sync readings to begin monitoring.",
            evaluated_at=now,
        )
        db.add(assessment)
        db.commit()
        db.refresh(assessment)
        return assessment

    # Pull the latest non-null reading per metric so manual BP entries never mask wearable SpO2/HR
    def _latest_val(attr: str) -> Optional[float]:
        for r in recent_rows:
            v = getattr(r, attr)
            if v is not None:
                return float(v)
        return None

    latest_spo2 = _latest_val("spo2_percent")
    latest_hr = _latest_val("heart_rate_bpm")
    latest_sleep = _latest_val("sleep_duration_hrs")
    latest_stress = _latest_val("stress_score")
    latest_steps = _latest_val("step_count")
    baselines = get_baselines_map(db, user_id)

    triggering: List[str] = []
    details: List[str] = []
    max_z = 0.0
    spo2_critical = False

    # 1. Deterministic SpO2 < 95% High-Risk override
    if latest_spo2 is not None and latest_spo2 < REF_SPO2_LOW:
        if not has_resp_baseline:
            spo2_critical = True
            triggering.append("spo2")
            details.append(f"Blood oxygen (SpO2) dropped to {latest_spo2:.1f}%, below the 95% safe threshold")
        else:
            triggering.append("spo2")
            details.append(f"SpO2 is {latest_spo2:.1f}% (contextualized by documented respiratory baseline)")

    # 2. Heart Rate vs reference & 30-day baseline
    if latest_hr is not None:
        hr = latest_hr
        hr_base = baselines.get("heart_rate")
        if hr < REF_HR_LOW or hr > REF_HR_HIGH:
            triggering.append("heart_rate")
            details.append(f"Heart rate ({hr:.0f} bpm) is outside the 60–90 bpm resting reference range")
        elif hr_base and hr_base.status == "READY" and hr_base.mean is not None and hr_base.std_dev:
            z = abs(hr - hr_base.mean) / max(hr_base.std_dev, 3.0)
            max_z = max(max_z, z)
            if z >= settings.RISK_MODERATE_Z_THRESHOLD:
                triggering.append("heart_rate")
                details.append(
                    f"Heart rate ({hr:.0f} bpm) deviated from your 30-day personal baseline ({hr_base.mean:.0f} bpm)"
                )

    # 3. Sleep Duration
    if latest_sleep is not None:
        slp = latest_sleep
        if slp < REF_SLEEP_LOW or slp > REF_SLEEP_HIGH:
            triggering.append("sleep")
            details.append(f"Sleep duration ({slp:.1f} hrs) is outside the 6–9 hour adult target")

    # 4. Stress Score
    if latest_stress is not None and latest_stress >= REF_STRESS_HIGH:
        triggering.append("stress")
        details.append(f"Stress score ({latest_stress:.0f}/100) is elevated")

    # 5. Daily Steps vs personal baseline
    steps_base = baselines.get("steps")
    if latest_steps is not None and steps_base and steps_base.status == "READY" and steps_base.mean:
        if latest_steps < steps_base.mean * 0.45:
            triggering.append("steps")
            details.append(
                f"Daily steps ({int(latest_steps):,}) are notably lower than your 30-day average ({steps_base.mean:,.0f})"
            )

    # 6. Anomaly persistence duration (hours across consecutive recent abnormal records)
    anomaly_duration_hrs = _compute_anomaly_duration(recent_rows, baselines)

    # 7. Daily alert frequency (last 24h)
    since_24h = now - timedelta(hours=24)
    daily_alert_count = (
        db.query(AlertLog)
        .filter(AlertLog.user_id == user_id, AlertLog.created_at >= since_24h)
        .count()
    )

    # 8. Scikit-learn IsolationForest multi-indicator anomaly score
    ml_score = _run_isolation_forest(recent_rows)

    # 9. Final classification
    if spo2_critical:
        risk_level = "HIGH_EMERGENCY"
    elif (
        len(triggering) >= 3
        or max_z >= settings.RISK_HIGH_Z_THRESHOLD
        or daily_alert_count >= settings.RISK_HIGH_DAILY_ALERT_FREQ
        or (len(triggering) >= 2 and anomaly_duration_hrs >= 24.0)
    ):
        risk_level = "HIGH_EMERGENCY"
    elif (
        len(triggering) >= 1
        or max_z >= settings.RISK_MODERATE_Z_THRESHOLD
        or (ml_score is not None and ml_score < -0.15 and anomaly_duration_hrs >= settings.RISK_ANOMALY_PERSISTENCE_HOURS)
    ):
        risk_level = "MODERATE_UNFIT"
    else:
        risk_level = "LOW_FIT"

    explanation = _build_plain_explanation(risk_level, details, anomaly_duration_hrs, daily_alert_count, baselines)

    import json
    assessment = RiskAssessment(
        user_id=user_id,
        risk_level=risk_level,
        triggering_metrics_json=json.dumps(sorted(set(triggering))),
        anomaly_duration_hrs=round(anomaly_duration_hrs, 1),
        daily_alert_count=daily_alert_count,
        spo2_critical_flag=spo2_critical,
        ml_anomaly_score=ml_score,
        explanation_text=explanation,
        evaluated_at=now,
    )
    db.add(assessment)
    db.commit()
    db.refresh(assessment)
    return assessment


def _compute_anomaly_duration(rows_desc: List[HealthMeasurement], baselines: Dict[str, PersonalBaseline]) -> float:
    if not rows_desc:
        return 0.0
    abnormal_times: List[datetime] = []
    for r in rows_desc:
        is_abn = False
        if r.spo2_percent is not None and r.spo2_percent < REF_SPO2_LOW:
            is_abn = True
        if r.heart_rate_bpm is not None and (r.heart_rate_bpm < REF_HR_LOW or r.heart_rate_bpm > REF_HR_HIGH):
            is_abn = True
        if r.sleep_duration_hrs is not None and (r.sleep_duration_hrs < REF_SLEEP_LOW or r.sleep_duration_hrs > REF_SLEEP_HIGH):
            is_abn = True
        if r.stress_score is not None and r.stress_score >= REF_STRESS_HIGH:
            is_abn = True
        if is_abn:
            dt = r.recorded_at if r.recorded_at.tzinfo else r.recorded_at.replace(tzinfo=timezone.utc)
            abnormal_times.append(dt)
        else:
            break
    if len(abnormal_times) <= 1:
        return 1.0 if len(abnormal_times) == 1 else 0.0
    return max(1.0, (abnormal_times[0] - abnormal_times[-1]).total_seconds() / 3600.0)


def _run_isolation_forest(rows_desc: List[HealthMeasurement]) -> Optional[float]:
    matrix = []
    for r in rows_desc:
        if r.heart_rate_bpm is not None and r.spo2_percent is not None:
            matrix.append([
                float(r.heart_rate_bpm),
                float(r.spo2_percent),
                float(r.step_count or 4000),
                float(r.stress_score or 35.0),
                float(r.sleep_duration_hrs or 7.0),
            ])
    if len(matrix) < 10:
        return None
    X = np.array(matrix, dtype=float)
    clf = IsolationForest(contamination=0.1, random_state=42, n_estimators=50)
    clf.fit(X[1:])
    score = float(clf.decision_function(X[:1])[0])
    return round(score, 4)


def _build_plain_explanation(
    risk_level: str,
    details: List[str],
    duration_hrs: float,
    daily_alerts: int,
    baselines: Dict[str, PersonalBaseline],
) -> str:
    building = any(b.status == "BUILDING_PERSONAL_BASELINE" for b in baselines.values())
    baseline_note = " (Note: your 30-day personal baseline is still building.)" if building else ""

    if risk_level == "LOW_FIT":
        return (
            "Your recent heart rate, blood oxygen, sleep, and activity readings are consistent with your usual baseline "
            f"and within healthy reference ranges.{baseline_note}"
        )

    joined = "; ".join(details) if details else "Multiple indicators showed a sustained shift from your 30-day baseline"
    dur_text = f" Observed across ~{duration_hrs:.0f} hour(s)" if duration_hrs > 0 else ""
    freq_text = f" with {daily_alerts} alert(s) in the last 24 hours." if daily_alerts > 0 else "."

    if risk_level == "HIGH_EMERGENCY":
        return (
            f"High-priority attention needed: {joined}.{dur_text}{freq_text} "
            "Please rest, check how you feel, and seek prompt medical evaluation or call 999 if you feel unwell."
        )

    return (
        f"Moderate change detected: {joined}.{dur_text}{freq_text} "
        "Continue monitoring your readings and consider consulting a healthcare professional if this persists."
    )
