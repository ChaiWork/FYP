from datetime import datetime, timedelta, timezone
from app.models import User
from app.security.auth import hash_password


def _auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_complete_12_step_workflow_and_rbac(client, db_session):
    # 1. Primary user registers & acknowledges mandatory disclaimers
    r_reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Lim Mei Ling",
            "email": "meiling@example.com",
            "password": "Password123!",
            "role": "PRIMARY",
        },
    )
    assert r_reg.status_code == 201
    primary_token = r_reg.json()["access_token"]
    primary_id = r_reg.json()["user"]["id"]

    r_ack = client.post(
        "/api/v1/auth/acknowledge-disclaimers",
        headers=_auth_header(primary_token),
        json={"non_mda_disclaimer_ack": True, "ai_disclaimer_ack": True},
    )
    assert r_ack.status_code == 200
    assert r_ack.json()["non_mda_disclaimer_ack"] is True
    assert r_ack.json()["ai_disclaimer_ack"] is True

    # 2. Primary user creates AES-256 encrypted health profile
    r_prof = client.put(
        "/api/v1/profile",
        headers=_auth_header(primary_token),
        json={
            "age": 67,
            "sex": "Female",
            "chronic_condition": "HYPERTENSION",
            "documented_respiratory_baseline": False,
            "emergency_contact": "Jason Lim (+60129998888)",
        },
    )
    assert r_prof.status_code == 200
    assert r_prof.json()["age"] == 67
    assert r_prof.json()["chronic_condition"] == "HYPERTENSION"

    # 3-4. Sync 10 days of wearable readings + 1 low-battery artifact + manual BP
    now = datetime.now(timezone.utc)
    records = []
    for d in range(10, 0, -1):
        records.append(
            {
                "client_record_id": f"rec_day_{d}",
                "recorded_at": (now - timedelta(days=d)).isoformat(),
                "heart_rate_bpm": 70.0,
                "spo2_percent": 98.0,
                "step_count": 5200,
                "stress_score": 30.0,
                "sleep_duration_hrs": 7.4,
                "device_source": "health_connect",
                "watch_brand": "Garmin",
                "battery_percent": 80,
            }
        )
    # Low-battery artifact should be filtered
    records.append(
        {
            "client_record_id": "rec_low_batt",
            "recorded_at": (now - timedelta(hours=2)).isoformat(),
            "heart_rate_bpm": 185.0,
            "spo2_percent": 82.0,
            "battery_percent": 5,
            "device_source": "health_connect",
        }
    )
    r_sync = client.post("/api/v1/telemetry/sync", headers=_auth_header(primary_token), json={"records": records})
    assert r_sync.status_code == 200
    assert r_sync.json()["inserted"] == 11
    assert r_sync.json()["artifacts_filtered"] == 1

    # Idempotent re-sync skips duplicates
    r_resync = client.post("/api/v1/telemetry/sync", headers=_auth_header(primary_token), json={"records": records})
    assert r_resync.status_code == 200
    assert r_resync.json()["skipped_duplicates"] == 11

    # Manual BP entry
    r_bp = client.post(
        "/api/v1/telemetry/blood-pressure",
        headers=_auth_header(primary_token),
        json={"systolic_bp": 128, "diastolic_bp": 82},
    )
    assert r_bp.status_code == 201
    assert r_bp.json()["systolic_bp"] == 128

    # 5-7. Baseline & Low (Fit) risk check
    r_base = client.get("/api/v1/baseline", headers=_auth_header(primary_token))
    assert r_base.status_code == 200
    hr_base = [b for b in r_base.json() if b["metric"] == "heart_rate"][0]
    assert hr_base["status"] == "READY"
    assert hr_base["mean"] == 70.0

    # 8. Trigger SpO2 < 95% High-Risk override
    r_high = client.post(
        "/api/v1/telemetry/sync",
        headers=_auth_header(primary_token),
        json={
            "records": [
                {
                    "client_record_id": "rec_spo2_drop",
                    "recorded_at": now.isoformat(),
                    "heart_rate_bpm": 98.0,
                    "spo2_percent": 92.5,
                    "step_count": 1200,
                    "stress_score": 68.0,
                    "sleep_duration_hrs": 5.5,
                    "battery_percent": 75,
                }
            ]
        },
    )
    assert r_high.status_code == 200
    assert r_high.json()["risk_level"] == "HIGH_EMERGENCY"
    assert r_high.json()["spo2_critical_flag"] is True

    # 9-10. Caregiver registers, links via pairing code, and views alert
    r_cg_reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Jason Lim",
            "email": "jason@example.com",
            "password": "Password123!",
            "role": "CAREGIVER",
        },
    )
    assert r_cg_reg.status_code == 201
    cg_token = r_cg_reg.json()["access_token"]

    # Unlinked caregiver must be blocked (403)
    r_idor = client.get(f"/api/v1/telemetry/latest?user_id={primary_id}", headers=_auth_header(cg_token))
    assert r_idor.status_code == 403

    # Primary generates pairing code & caregiver redeems it
    r_inv = client.post("/api/v1/caregiver/invite", headers=_auth_header(primary_token))
    assert r_inv.status_code == 201
    code = r_inv.json()["pairing_code"]

    r_link = client.post("/api/v1/caregiver/link", headers=_auth_header(cg_token), json={"pairing_code": code})
    assert r_link.status_code == 200
    link_id = r_link.json()["id"]

    # Caregiver can now read latest metrics & alerts, but CANNOT edit profile or sync telemetry
    r_cg_latest = client.get(f"/api/v1/telemetry/latest?user_id={primary_id}", headers=_auth_header(cg_token))
    assert r_cg_latest.status_code == 200
    assert r_cg_latest.json()["spo2"]["value"] == 92.5

    r_cg_write = client.put(
        "/api/v1/profile",
        headers=_auth_header(cg_token),
        json={"age": 50, "sex": "Female", "chronic_condition": "NONE", "emergency_contact": "X"},
    )
    assert r_cg_write.status_code == 403

    # 11-12. Caregiver views alert & responds Seeking Help
    r_alerts = client.get(f"/api/v1/alerts?user_id={primary_id}", headers=_auth_header(cg_token))
    assert r_alerts.status_code == 200
    assert len(r_alerts.json()) >= 1
    alert_id = r_alerts.json()[0]["id"]

    r_resp = client.patch(
        f"/api/v1/alerts/{alert_id}/respond",
        headers=_auth_header(cg_token),
        json={"response_type": "SEEKING_HELP"},
    )
    assert r_resp.status_code == 200
    assert r_resp.json()["response_type"] == "SEEKING_HELP"

    # Caregiver generates & downloads clinic PDF report
    r_pdf = client.post(
        "/api/v1/reports/generate",
        headers=_auth_header(cg_token),
        json={"user_id": primary_id, "days": 30},
    )
    assert r_pdf.status_code == 201
    rep_id = r_pdf.json()["id"]
    r_dl = client.get(f"/api/v1/reports/{rep_id}/download", headers=_auth_header(cg_token))
    assert r_dl.status_code == 200
    assert r_dl.headers["content-type"] == "application/pdf"

    # Revoking caregiver access immediately blocks further reads
    r_rev = client.delete(f"/api/v1/caregiver/links/{link_id}", headers=_auth_header(primary_token))
    assert r_rev.status_code == 200
    r_after_rev = client.get(f"/api/v1/telemetry/latest?user_id={primary_id}", headers=_auth_header(cg_token))
    assert r_after_rev.status_code == 403


def test_ai_red_flag_and_admin_phi_isolation(client, db_session):
    # Create Admin directly in DB
    admin = User(
        full_name="Sys Admin",
        email="sysadmin@carebeacon.demo",
        password_hash=hash_password("AdminPass123!"),
        role="ADMIN",
        account_status="ACTIVE",
    )
    db_session.add(admin)
    db_session.commit()

    r_admin_login = client.post(
        "/api/v1/auth/login",
        json={"email": "sysadmin@carebeacon.demo", "password": "AdminPass123!"},
    )
    admin_token = r_admin_login.json()["access_token"]

    # Register Primary User
    r_reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Ali", "email": "ali@example.com", "password": "Password123!", "role": "PRIMARY"},
    )
    p_token = r_reg.json()["access_token"]
    p_id = r_reg.json()["user"]["id"]

    # Admin can access system-health & audit logs, but is strictly blocked (403) from PHI
    assert client.get("/api/v1/admin/system-health", headers=_auth_header(admin_token)).status_code == 200
    assert client.get("/api/v1/admin/audit-logs", headers=_auth_header(admin_token)).status_code == 200
    assert client.get(f"/api/v1/telemetry/latest?user_id={p_id}", headers=_auth_header(admin_token)).status_code == 403
    assert client.get(f"/api/v1/profile?user_id={p_id}", headers=_auth_header(admin_token)).status_code == 403

    # AI Virtual Caregiver immediate 999 red-flag escalation
    r_chat = client.post(
        "/api/v1/ai/chat",
        headers=_auth_header(p_token),
        json={"message": "I have severe chest pain and feel faint"},
    )
    assert r_chat.status_code == 200
    assert r_chat.json()["is_emergency_escalation"] is True
    assert r_chat.json()["emergency_number"] == "999"
    assert "999" in r_chat.json()["reply"]

    # Normal AI Virtual Caregiver query
    r_normal = client.post(
        "/api/v1/ai/chat",
        headers=_auth_header(p_token),
        json={"message": "How can I improve my sleep habits?"},
    )
    assert r_normal.status_code == 200
    assert r_normal.json()["is_emergency_escalation"] is False
    assert "not a medical diagnosis" in r_normal.json()["disclaimer"].lower()
