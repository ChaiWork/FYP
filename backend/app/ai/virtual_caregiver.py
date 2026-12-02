from datetime import datetime, timezone
from typing import AsyncGenerator, Dict, List
from sqlalchemy.orm import Session
from app.ai.guardrails import (
    AI_NON_DIAGNOSTIC_DISCLAIMER,
    detect_red_flag_symptoms,
    enforce_post_generation_guardrails,
)
from app.ai.vector_store import search_similar_documents
from app.config import get_settings
from app.models import (
    ChatMessage,
    HealthMeasurement,
    HealthProfile,
    RiskAssessment,
    SymptomMoodCheckIn,
)
from app.notifications.alert_manager import create_and_dispatch_alert
from app.security.encryption import decrypt_field
from app.services.baseline_service import get_baselines_map

SYSTEM_PROMPT = """You are CareBeacon's AI Virtual Caregiver, a calm, supportive English-language wellness assistant for adults and older individuals in Malaysia.
Follow these strict rules on every response:
1. Prioritize the user's personal 30-day baseline and recent measurements over generic population averages.
2. Contextualize wellness guidance appropriately for Malaysian and broader Asian users and body builds without inventing unvalidated ethnic-specific clinical thresholds.
3. NEVER diagnose any medical condition, NEVER prescribe medication, NEVER recommend changing medication dosages or stopping medication, and NEVER contradict a licensed healthcare professional.
4. Never fabricate measurements or medical history. Cite only the numbers provided in the retrieved personal context.
5. Use plain, clear, non-technical language suitable for older adults and family caregivers.
6. Encourage consulting a licensed doctor or visiting a clinic if abnormal patterns persist."""


def _build_personal_context(db: Session, user_id: str, query: str) -> tuple[str, int]:
    profile = db.query(HealthProfile).filter(HealthProfile.user_id == user_id).first()
    profile_text = "No health profile recorded yet."
    if profile:
        try:
            age = decrypt_field(profile.age_encrypted)
            sex = decrypt_field(profile.sex_encrypted)
        except Exception:
            age, sex = "Unknown", "Unknown"
        profile_text = (
            f"Age: {age}, Sex: {sex}, Chronic Condition: {profile.chronic_condition}, "
            f"Documented Respiratory Baseline: {profile.documented_respiratory_baseline}"
        )

    baselines = get_baselines_map(db, user_id)
    baseline_lines = []
    for metric, b in baselines.items():
        if b.mean is not None:
            baseline_lines.append(f"- {metric}: mean {b.mean}, median {b.median}, SD {b.std_dev} ({b.status})")
    baseline_text = "\n".join(baseline_lines) if baseline_lines else "Personal baseline is still building."

    recent = (
        db.query(HealthMeasurement)
        .filter(HealthMeasurement.user_id == user_id, HealthMeasurement.is_artifact_filtered.is_(False))
        .order_by(HealthMeasurement.recorded_at.desc())
        .limit(7)
        .all()
    )
    recent_lines = []
    for r in recent:
        parts = [f"{r.recorded_at.strftime('%Y-%m-%d %H:%M')}:"]
        if r.heart_rate_bpm is not None:
            parts.append(f"HR {r.heart_rate_bpm:.0f} bpm")
        if r.spo2_percent is not None:
            parts.append(f"SpO2 {r.spo2_percent:.1f}%")
        if r.systolic_bp is not None and r.diastolic_bp is not None:
            parts.append(f"BP {r.systolic_bp}/{r.diastolic_bp} mmHg")
        if r.step_count is not None:
            parts.append(f"Steps {r.step_count:,}")
        if r.stress_score is not None:
            parts.append(f"Stress {r.stress_score:.0f}/100")
        if r.sleep_duration_hrs is not None:
            parts.append(f"Sleep {r.sleep_duration_hrs:.1f} hrs")
        recent_lines.append(" ".join(parts))
    recent_text = "\n".join(recent_lines) if recent_lines else "No recent measurements."

    latest_risk = (
        db.query(RiskAssessment)
        .filter(RiskAssessment.user_id == user_id)
        .order_by(RiskAssessment.evaluated_at.desc())
        .first()
    )
    risk_text = (
        f"Latest Risk: {latest_risk.risk_level} — {latest_risk.explanation_text}"
        if latest_risk
        else "No risk assessment recorded yet."
    )

    checkins = (
        db.query(SymptomMoodCheckIn)
        .filter(SymptomMoodCheckIn.user_id == user_id)
        .order_by(SymptomMoodCheckIn.logged_at.desc())
        .limit(3)
        .all()
    )
    checkin_text = (
        "\n".join(
            f"- {c.logged_at.strftime('%Y-%m-%d')}: mood={c.mood_tag or 'skipped'}, note={c.free_text_note or 'none'}"
            for c in checkins
        )
        if checkins
        else "No recent mood/symptom check-ins."
    )

    vector_hits = search_similar_documents(db, user_id, query, limit=4)
    rag_text = "\n".join(f"- {doc.summary_text}" for doc, _ in vector_hits) if vector_hits else "None"

    context = (
        f"USER PROFILE:\n{profile_text}\n\n"
        f"30-DAY PERSONAL BASELINE:\n{baseline_text}\n\n"
        f"RECENT READINGS (newest first):\n{recent_text}\n\n"
        f"CURRENT RISK ASSESSMENT:\n{risk_text}\n\n"
        f"RECENT MOOD & SYMPTOM CHECK-INS:\n{checkin_text}\n\n"
        f"RETRIEVED PERSONAL HISTORY (pgvector):\n{rag_text}"
    )
    return context, len(vector_hits) + len(recent_lines)


def _deterministic_grounded_reply(query: str, db: Session, user_id: str) -> str:
    """
    Grounded non-fabricated wellness response when LLM_API_KEY is not configured,
    citing only real PostgreSQL readings and 30-day baselines.
    """
    q = query.lower()
    baselines = get_baselines_map(db, user_id)
    latest = (
        db.query(HealthMeasurement)
        .filter(HealthMeasurement.user_id == user_id, HealthMeasurement.is_artifact_filtered.is_(False))
        .order_by(HealthMeasurement.recorded_at.desc())
        .first()
    )
    latest_risk = (
        db.query(RiskAssessment)
        .filter(RiskAssessment.user_id == user_id)
        .order_by(RiskAssessment.evaluated_at.desc())
        .first()
    )

    if not latest:
        return (
            "I don't see any wearable measurements synced yet. Once your smartwatch syncs via Health Connect "
            "or you load demo data, I can explain your heart rate, SpO2, sleep, stress, steps, and blood pressure trends."
        )

    parts: List[str] = []
    if "risk" in q or "moderate" in q or "high" in q or "status" in q:
        if latest_risk:
            parts.append(f"Your current status is {latest_risk.risk_level.replace('_', ' ')}. {latest_risk.explanation_text}")
    if "heart" in q or "hr" in q or "pulse" in q or "explain" in q or "reading" in q:
        hr_b = baselines.get("heart_rate")
        if latest.heart_rate_bpm is not None:
            b_txt = f" compared with your 30-day baseline of {hr_b.mean:.0f} bpm" if hr_b and hr_b.mean else ""
            parts.append(f"Your latest heart rate is {latest.heart_rate_bpm:.0f} bpm{b_txt}.")
    if "sleep" in q or "improve" in q or "rest" in q or "explain" in q:
        slp_b = baselines.get("sleep")
        if latest.sleep_duration_hrs is not None:
            b_txt = f" (30-day average: {slp_b.mean:.1f} hrs)" if slp_b and slp_b.mean else ""
            parts.append(
                f"Your latest sleep duration is {latest.sleep_duration_hrs:.1f} hours{b_txt}. "
                "Maintaining a consistent bedtime, limiting late caffeine, and keeping a cool, quiet bedroom can support steadier rest."
            )
    if "spo2" in q or "oxygen" in q:
        if latest.spo2_percent is not None:
            parts.append(f"Your latest SpO2 reading is {latest.spo2_percent:.1f}% (healthy adult reference: 95–100%).")

    if not parts:
        hr_str = f"{latest.heart_rate_bpm:.0f} bpm" if latest.heart_rate_bpm is not None else "N/A"
        spo2_str = f"{latest.spo2_percent:.1f}%" if latest.spo2_percent is not None else "N/A"
        slp_str = f"{latest.sleep_duration_hrs:.1f} hrs" if latest.sleep_duration_hrs is not None else "N/A"
        steps_str = f"{latest.step_count:,}" if latest.step_count is not None else "N/A"
        parts.append(
            f"Based on your latest synced readings — Heart Rate: {hr_str}, SpO2: {spo2_str}, "
            f"Sleep: {slp_str}, Steps: {steps_str} — "
            + (latest_risk.explanation_text if latest_risk else "your readings are being tracked against your 30-day personal baseline.")
        )

    parts.append("Remember that smartwatch readings are approximate; please consult a licensed healthcare professional if you feel unwell.")
    return " ".join(parts)


async def run_virtual_caregiver_chat(db: Session, user_id: str, user_message: str) -> Dict:
    now = datetime.now(timezone.utc)
    db.add(ChatMessage(user_id=user_id, sender="user", content=user_message, is_emergency_escalation=False, created_at=now))
    db.commit()

    # 1. Immediate Red-Flag Emergency Screening (bypasses RAG delay)
    is_red_flag, emergency_msg = detect_red_flag_symptoms(user_message)
    if is_red_flag:
        create_and_dispatch_alert(
            db=db,
            user_id=user_id,
            alert_type="RED_FLAG",
            risk_severity="URGENT",
            message=f"Urgent red-flag symptom reported in AI Virtual Caregiver: '{user_message[:140]}'",
            bypass_cooldown=True,
        )
        db.add(
            ChatMessage(
                user_id=user_id,
                sender="assistant",
                content=emergency_msg,
                is_emergency_escalation=True,
                created_at=datetime.now(timezone.utc),
            )
        )
        db.commit()
        return {
            "reply": emergency_msg,
            "is_emergency_escalation": True,
            "emergency_number": "999",
            "disclaimer": AI_NON_DIAGNOSTIC_DISCLAIMER,
            "retrieved_context_count": 0,
            "created_at": datetime.now(timezone.utc),
        }

    # 2. Retrieve personal context from PostgreSQL + pgvector
    context_text, ctx_count = _build_personal_context(db, user_id, user_message)
    settings = get_settings()

    draft_reply = ""
    if settings.LLM_API_KEY:
        try:
            from langchain_core.messages import HumanMessage, SystemMessage
            from langchain_openai import ChatOpenAI

            llm = ChatOpenAI(
                api_key=settings.LLM_API_KEY,
                base_url=settings.LLM_BASE_URL,
                model=settings.LLM_MODEL,
                temperature=0.3,
            )
            messages = [
                SystemMessage(content=SYSTEM_PROMPT),
                HumanMessage(
                    content=f"PERSONAL HEALTH CONTEXT:\n{context_text}\n\nUSER QUESTION:\n{user_message}"
                ),
            ]
            resp = await llm.ainvoke(messages)
            draft_reply = str(resp.content)
        except Exception:
            draft_reply = _deterministic_grounded_reply(user_message, db, user_id)
    else:
        draft_reply = _deterministic_grounded_reply(user_message, db, user_id)

    safe_reply = enforce_post_generation_guardrails(draft_reply)
    reply_time = datetime.now(timezone.utc)
    db.add(
        ChatMessage(
            user_id=user_id,
            sender="assistant",
            content=safe_reply,
            is_emergency_escalation=False,
            created_at=reply_time,
        )
    )
    db.commit()

    return {
        "reply": safe_reply,
        "is_emergency_escalation": False,
        "emergency_number": None,
        "disclaimer": AI_NON_DIAGNOSTIC_DISCLAIMER,
        "retrieved_context_count": ctx_count,
        "created_at": reply_time,
    }


async def stream_virtual_caregiver_chat(db: Session, user_id: str, user_message: str) -> AsyncGenerator[str, None]:
    result = await run_virtual_caregiver_chat(db, user_id, user_message)
    words = result["reply"].split(" ")
    for i, w in enumerate(words):
        chunk = w + (" " if i < len(words) - 1 else "")
        yield chunk
