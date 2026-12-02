from datetime import datetime, timedelta, timezone
import numpy as np
from sqlalchemy.orm import Session
from app.ai.vector_store import index_health_document
from app.models import (
    AlertLog,
    CaregiverLink,
    HealthMeasurement,
    HealthProfile,
    SymptomMoodCheckIn,
    User,
)
from app.notifications.alert_manager import create_and_dispatch_alert
from app.risk_engine.engine import evaluate_user_risk
from app.security.auth import hash_password
from app.security.encryption import encrypt_field
from app.services.baseline_service import compute_user_baselines


def seed_demo_environment(db: Session) -> dict:
    """
    Idempotently seeds demo accounts and 30 days of clearly labelled fictional sample data:
    - Primary User: ahmad.rahman@carebeacon.demo / CareBeacon123!
    - Caregiver:    aisyah.rahman@carebeacon.demo / CareBeacon123!
    - Admin:        admin@carebeacon.demo / AdminBeacon123!
    """
    primary = db.query(User).filter(User.email == "ahmad.rahman@carebeacon.demo").first()
    if not primary:
        now = datetime.now(timezone.utc)
        primary = User(
            full_name="Ahmad bin Rahman (Demo)",
            email="ahmad.rahman@carebeacon.demo",
            password_hash=hash_password("CareBeacon123!"),
            role="PRIMARY",
            account_status="ACTIVE",
            non_mda_disclaimer_ack=True,
            non_mda_ack_at=now,
            ai_disclaimer_ack=True,
            ai_ack_at=now,
        )
        db.add(primary)
        db.commit()
        db.refresh(primary)

        db.add(
            HealthProfile(
                user_id=primary.id,
                age_encrypted=encrypt_field("64"),
                sex_encrypted=encrypt_field("Male"),
                chronic_condition="HYPERTENSION",
                documented_respiratory_baseline=False,
                emergency_contact_encrypted=encrypt_field("Aisyah Rahman (+60 12-345 6789)"),
            )
        )
        db.commit()

    caregiver = db.query(User).filter(User.email == "aisyah.rahman@carebeacon.demo").first()
    if not caregiver:
        caregiver = User(
            full_name="Aisyah Rahman (Demo Caregiver)",
            email="aisyah.rahman@carebeacon.demo",
            password_hash=hash_password("CareBeacon123!"),
            role="CAREGIVER",
            account_status="ACTIVE",
            non_mda_disclaimer_ack=True,
            ai_disclaimer_ack=True,
        )
        db.add(caregiver)
        db.commit()
        db.refresh(caregiver)

    admin = db.query(User).filter(User.email == "admin@carebeacon.demo").first()
    if not admin:
        admin = User(
            full_name="System Administrator",
            email="admin@carebeacon.demo",
            password_hash=hash_password("AdminBeacon123!"),
            role="ADMIN",
            account_status="ACTIVE",
            non_mda_disclaimer_ack=True,
            ai_disclaimer_ack=True,
        )
        db.add(admin)
        db.commit()
        db.refresh(admin)

    link = (
        db.query(CaregiverLink)
        .filter(
            CaregiverLink.primary_user_id == primary.id,
            CaregiverLink.caregiver_id == caregiver.id,
            CaregiverLink.is_active.is_(True),
        )
        .first()
    )
    if not link:
        db.add(
            CaregiverLink(
                primary_user_id=primary.id,
                caregiver_id=caregiver.id,
                pairing_code="DEMO2026",
                expires_at=datetime.now(timezone.utc) + timedelta(days=365),
                permission="VIEW_ONLY",
                is_active=True,
            )
        )
        db.commit()

    existing_count = db.query(HealthMeasurement).filter(HealthMeasurement.user_id == primary.id).count()
    if existing_count == 0:
        rng = np.random.default_rng(42)
        now = datetime.now(timezone.utc)
        for days_ago in range(30, 0, -1):
            rec_time = now - timedelta(days=days_ago)
            hr = float(round(72 + rng.normal(0, 3.5), 1))
            spo2 = float(round(min(99.5, max(96.0, 97.8 + rng.normal(0, 0.5))), 1))
            steps = int(max(2500, 5600 + rng.normal(0, 900)))
            stress = float(round(min(85, max(15, 36 + rng.normal(0, 7))), 1))
            sleep = float(round(min(9.0, max(5.5, 7.2 + rng.normal(0, 0.5))), 2))
            sys_bp = int(124 + rng.normal(0, 4)) if days_ago % 3 == 0 else None
            dia_bp = int(78 + rng.normal(0, 3)) if days_ago % 3 == 0 else None

            db.add(
                HealthMeasurement(
                    user_id=primary.id,
                    client_record_id=f"demo_day_{days_ago}",
                    recorded_at=rec_time,
                    heart_rate_bpm=hr,
                    spo2_percent=spo2,
                    systolic_bp=sys_bp,
                    diastolic_bp=dia_bp,
                    step_count=steps,
                    stress_score=stress,
                    sleep_duration_hrs=sleep,
                    device_source="health_connect_demo",
                    watch_brand="Huawei Watch",
                    battery_percent=82,
                    is_artifact_filtered=False,
                    is_demo_data=True,
                )
            )
        db.commit()

        compute_user_baselines(db, primary.id)
        evaluate_user_risk(db, primary.id)

        db.add(
            SymptomMoodCheckIn(
                user_id=primary.id,
                mood_tag="Calm",
                symptom_tags_json='["None"]',
                free_text_note="Feeling rested after morning walk.",
                has_red_flag_symptom=False,
                logged_at=now - timedelta(days=1),
            )
        )
        db.commit()

        index_health_document(
            db,
            primary.id,
            "30-day summary: Resting heart rate averages 72 bpm, SpO2 97.8%, sleep 7.2 hours, daily steps ~5,600. Blood pressure manually logged around 124/78 mmHg.",
            source_type="daily_summary",
        )

    return {"primary_user_id": primary.id, "caregiver_id": caregiver.id, "admin_id": admin.id}


def trigger_demo_scenario(db: Session, user_id: str, scenario: str) -> dict:
    """
    Triggers Scenario A (Low/Fit), Scenario B (Moderate/Unfit), or Scenario C (High/Emergency SpO2 < 95%).
    Clearly marks generated records as is_demo_data=True.
    """
    now = datetime.now(timezone.utc)
    sc = scenario.upper()
    slug = now.strftime("%Y%m%d%H%M%S%f")

    if sc == "A":
        db.add(
            HealthMeasurement(
                user_id=user_id,
                client_record_id=f"demo_scen_A_{slug}",
                recorded_at=now,
                heart_rate_bpm=71.0,
                spo2_percent=98.0,
                systolic_bp=120,
                diastolic_bp=78,
                step_count=6100,
                stress_score=32.0,
                sleep_duration_hrs=7.5,
                device_source="health_connect_demo",
                watch_brand="Huawei Watch",
                battery_percent=88,
                is_demo_data=True,
            )
        )
    elif sc == "B":
        # Persistent elevated resting HR + short sleep + elevated stress over 12 hours
        for h_offset in (12, 6, 0):
            db.add(
                HealthMeasurement(
                    user_id=user_id,
                    client_record_id=f"demo_scen_B_{slug}_{h_offset}",
                    recorded_at=now - timedelta(hours=h_offset),
                    heart_rate_bpm=96.0,
                    spo2_percent=96.2,
                    step_count=1900,
                    stress_score=78.0,
                    sleep_duration_hrs=4.8,
                    device_source="health_connect_demo",
                    watch_brand="Huawei Watch",
                    battery_percent=74,
                    is_demo_data=True,
                )
            )
    elif sc == "C":
        db.add(
            HealthMeasurement(
                user_id=user_id,
                client_record_id=f"demo_scen_C_{slug}",
                recorded_at=now,
                heart_rate_bpm=104.0,
                spo2_percent=92.0,
                step_count=1200,
                stress_score=82.0,
                sleep_duration_hrs=5.0,
                device_source="health_connect_demo",
                watch_brand="Huawei Watch",
                battery_percent=65,
                is_demo_data=True,
            )
        )
    else:
        raise ValueError("Scenario must be A, B, or C")

    db.commit()
    compute_user_baselines(db, user_id)
    assessment = evaluate_user_risk(db, user_id)

    alert = None
    if assessment.risk_level in ("MODERATE_UNFIT", "HIGH_EMERGENCY"):
        severity = "HIGH" if assessment.risk_level == "HIGH_EMERGENCY" else "MODERATE"
        alert = create_and_dispatch_alert(
            db=db,
            user_id=user_id,
            alert_type="RISK",
            risk_severity=severity,
            message=assessment.explanation_text,
            assessment_id=assessment.id,
            bypass_cooldown=(assessment.spo2_critical_flag or sc == "C"),
        )

    return {"scenario": sc, "risk_level": assessment.risk_level, "alert_id": alert.id if alert else None}
