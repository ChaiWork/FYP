import os
from datetime import datetime, timezone
from typing import Optional
import numpy as np
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session
from app.config import get_settings
from app.models import (
    AlertLog,
    ClinicalSummaryReport,
    HealthMeasurement,
    HealthProfile,
    RiskAssessment,
    SymptomMoodCheckIn,
    User,
)
from app.security.encryption import decrypt_field
from app.services.baseline_service import get_baselines_map


def generate_clinic_pdf(
    db: Session,
    target_user: User,
    generated_by_user_id: str,
    start_date: datetime,
    end_date: datetime,
) -> ClinicalSummaryReport:
    settings = get_settings()
    os.makedirs(settings.REPORTS_DIR, exist_ok=True)

    profile = db.query(HealthProfile).filter(HealthProfile.user_id == target_user.id).first()
    age_str, sex_str, cond_str = "N/A", "N/A", "NONE"
    if profile:
        try:
            age_str = decrypt_field(profile.age_encrypted)
            sex_str = decrypt_field(profile.sex_encrypted)
        except Exception:
            pass
        cond_str = profile.chronic_condition.replace("_", " ").title()

    measurements = (
        db.query(HealthMeasurement)
        .filter(
            HealthMeasurement.user_id == target_user.id,
            HealthMeasurement.recorded_at >= start_date,
            HealthMeasurement.recorded_at <= end_date,
            HealthMeasurement.is_artifact_filtered.is_(False),
        )
        .order_by(HealthMeasurement.recorded_at.desc())
        .all()
    )
    baselines = get_baselines_map(db, target_user.id)
    risks = (
        db.query(RiskAssessment)
        .filter(
            RiskAssessment.user_id == target_user.id,
            RiskAssessment.evaluated_at >= start_date,
            RiskAssessment.evaluated_at <= end_date,
        )
        .order_by(RiskAssessment.evaluated_at.desc())
        .limit(15)
        .all()
    )
    alerts = (
        db.query(AlertLog)
        .filter(
            AlertLog.user_id == target_user.id,
            AlertLog.created_at >= start_date,
            AlertLog.created_at <= end_date,
        )
        .order_by(AlertLog.created_at.desc())
        .limit(20)
        .all()
    )
    checkins = (
        db.query(SymptomMoodCheckIn)
        .filter(
            SymptomMoodCheckIn.user_id == target_user.id,
            SymptomMoodCheckIn.logged_at >= start_date,
            SymptomMoodCheckIn.logged_at <= end_date,
        )
        .order_by(SymptomMoodCheckIn.logged_at.desc())
        .limit(10)
        .all()
    )

    ts_slug = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"carebeacon_summary_{target_user.id[:8]}_{ts_slug}.pdf"
    filepath = os.path.join(settings.REPORTS_DIR, filename)

    doc = SimpleDocTemplate(filepath, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=16 * mm, bottomMargin=16 * mm)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("CBTitle", parent=styles["Heading1"], textColor=colors.HexColor("#10233E"), fontSize=18)
    h2_style = ParagraphStyle("CBH2", parent=styles["Heading2"], textColor=colors.HexColor("#10233E"), fontSize=13, spaceBefore=10)
    disclaimer_style = ParagraphStyle(
        "CBDisc",
        parent=styles["Normal"],
        fontSize=8.5,
        textColor=colors.HexColor("#526072"),
        backColor=colors.HexColor("#FEF3C7"),
        borderPadding=6,
    )

    story = [
        Paragraph("CareBeacon — Clinic Health Summary Report", title_style),
        Spacer(1, 4),
        Paragraph(
            "<b>NON-DIAGNOSTIC & HARDWARE DISCLAIMER:</b> Consumer smartwatches are not certified by Malaysia's "
            "Medical Device Authority (MDA under KKM via SIRIM). Wearable readings are approximate and may be affected "
            "by motion, skin perfusion, sensor differences, and battery level. This report supports health awareness "
            "and clinical discussion only and is not a medical diagnosis.",
            disclaimer_style,
        ),
        Spacer(1, 8),
        Paragraph(
            f"<b>Patient / Primary User:</b> {target_user.full_name} &nbsp;|&nbsp; "
            f"<b>Age:</b> {age_str} &nbsp;|&nbsp; <b>Sex:</b> {sex_str} &nbsp;|&nbsp; "
            f"<b>Condition:</b> {cond_str}<br/>"
            f"<b>Reporting Period:</b> {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')} &nbsp;|&nbsp; "
            f"<b>Total Valid Records:</b> {len(measurements)}",
            styles["Normal"],
        ),
        Paragraph("1. Health Metric Summary vs. 30-Day Personal Baseline", h2_style),
    ]

    def _stats(vals):
        if not vals:
            return "—", "—", "—"
        arr = np.array(vals, dtype=float)
        return f"{np.mean(arr):.1f}", f"{np.min(arr):.1f}", f"{np.max(arr):.1f}"

    hr_vals = [m.heart_rate_bpm for m in measurements if m.heart_rate_bpm is not None]
    spo2_vals = [m.spo2_percent for m in measurements if m.spo2_percent is not None]
    sys_vals = [m.systolic_bp for m in measurements if m.systolic_bp is not None]
    dia_vals = [m.diastolic_bp for m in measurements if m.diastolic_bp is not None]
    step_vals = [m.step_count for m in measurements if m.step_count is not None]
    stress_vals = [m.stress_score for m in measurements if m.stress_score is not None]
    sleep_vals = [m.sleep_duration_hrs for m in measurements if m.sleep_duration_hrs is not None]

    def _base_str(key, unit=""):
        b = baselines.get(key)
        return f"{b.mean:.1f}{unit}" if b and b.mean is not None else "Building"

    table_data = [
        ["Metric", "Period Avg", "Min", "Max", "30-Day Baseline"],
        ["Heart Rate (bpm)", *_stats(hr_vals), _base_str("heart_rate", " bpm")],
        ["SpO2 (%)", *_stats(spo2_vals), _base_str("spo2", "%")],
        ["Systolic BP (mmHg, manual)", *_stats(sys_vals), "Manual Cuff"],
        ["Diastolic BP (mmHg, manual)", *_stats(dia_vals), "Manual Cuff"],
        ["Daily Steps", *_stats(step_vals), _base_str("steps")],
        ["Stress Score (0-100)", *_stats(stress_vals), _base_str("stress")],
        ["Sleep Duration (hrs)", *_stats(sleep_vals), _base_str("sleep", " hrs")],
    ]
    t = Table(table_data, colWidths=[52 * mm, 28 * mm, 24 * mm, 24 * mm, 42 * mm])
    t.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#10233E")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E6DF")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F6F7F4")]),
        ])
    )
    story.append(t)

    story.append(Paragraph("2. Risk Assessment History", h2_style))
    if risks:
        for r in risks[:8]:
            story.append(
                Paragraph(
                    f"• <b>{r.evaluated_at.strftime('%Y-%m-%d %H:%M')}</b> — <b>{r.risk_level.replace('_', ' ')}</b>: {r.explanation_text}",
                    styles["Normal"],
                )
            )
    else:
        story.append(Paragraph("No risk assessments recorded in this period.", styles["Normal"]))

    story.append(Paragraph("3. Alert History & Caregiver Responses", h2_style))
    if alerts:
        for a in alerts[:10]:
            story.append(
                Paragraph(
                    f"• <b>{a.created_at.strftime('%Y-%m-%d %H:%M')}</b> [{a.alert_type} / {a.risk_severity}] "
                    f"Response: <b>{a.response_type}</b> — {a.message}",
                    styles["Normal"],
                )
            )
    else:
        story.append(Paragraph("No alerts recorded in this period.", styles["Normal"]))

    if checkins:
        story.append(Paragraph("4. Optional Mood & Symptom Check-Ins", h2_style))
        for c in checkins[:6]:
            story.append(
                Paragraph(
                    f"• <b>{c.logged_at.strftime('%Y-%m-%d')}</b> Mood: {c.mood_tag or 'N/A'} — {c.free_text_note or 'No notes'}",
                    styles["Normal"],
                )
            )

    doc.build(story)

    record = ClinicalSummaryReport(
        user_id=target_user.id,
        generated_by_user_id=generated_by_user_id,
        date_range_start=start_date,
        date_range_end=end_date,
        includes_non_mda_header=True,
        pdf_file_path=filepath,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record
