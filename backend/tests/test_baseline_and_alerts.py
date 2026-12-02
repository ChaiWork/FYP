from datetime import datetime, timedelta, timezone
from app.notifications.alert_manager import create_and_dispatch_alert, record_alert_response
from app.services.baseline_service import compute_user_baselines
from app.services.seed_service import seed_demo_environment, trigger_demo_scenario


def test_post_illness_recalibration_and_repeated_ignore_escalation(client, db_session):
    seeded = seed_demo_environment(db_session)
    primary_id = seeded["primary_user_id"]
    caregiver_id = seeded["caregiver_id"]

    # Recalibrate baseline after illness
    baselines = compute_user_baselines(db_session, primary_id, exclude_transient_illness=True)
    hr_b = [b for b in baselines if b.metric == "heart_rate"][0]
    assert hr_b.status == "READY"
    assert hr_b.mean is not None

    # Trigger Scenario B (Moderate) and Scenario C (High SpO2 < 95%)
    res_b = trigger_demo_scenario(db_session, primary_id, "B")
    assert res_b["risk_level"] in ("MODERATE_UNFIT", "HIGH_EMERGENCY")

    res_c = trigger_demo_scenario(db_session, primary_id, "C")
    assert res_c["risk_level"] == "HIGH_EMERGENCY"
    assert res_c["alert_id"] is not None

    # Test cooldown suppression for same severity within 120 minutes
    a1 = create_and_dispatch_alert(db_session, primary_id, "STALE_DATA", "MODERATE", "Stale test 1")
    a2 = create_and_dispatch_alert(db_session, primary_id, "STALE_DATA", "MODERATE", "Stale test 2")
    assert a1.status == "PENDING"
    assert a2.status == "SUPPRESSED"

    # Test repeated IGNORE escalation
    a3 = create_and_dispatch_alert(db_session, primary_id, "RISK", "HIGH", "High risk 1", bypass_cooldown=True)
    a4 = create_and_dispatch_alert(db_session, primary_id, "RISK", "HIGH", "High risk 2", bypass_cooldown=True)
    r3 = record_alert_response(db_session, a3, caregiver_id, "IGNORE")
    assert r3.consecutive_ignore_count == 1
    assert r3.escalation_required is False

    r4 = record_alert_response(db_session, a4, caregiver_id, "IGNORE")
    assert r4.consecutive_ignore_count >= 2
    assert r4.escalation_required is True
