# CareBeacon — Product Truth (`PRODUCT.md`)

## Product Identity
CareBeacon is an AI-based wearable health monitoring platform designed to help everyday adults and older individuals living independently in Malaysia understand their wearable health measurements, detect multi-indicator health risks early, receive safe non-diagnostic wellness guidance, and keep authorized family caregivers informed remotely.

## Target Users & Roles
1. **Primary User (Monitored Individual — Flutter Android App, Android 9.0+ / API 28+)**
   - Everyday adults and older adults living independently.
   - Syncs smartwatch telemetry via **Android Health Connect** and **Google Fit**, manually logs home-cuff blood pressure, views 6 core health metrics and 30-day baseline trends, logs optional mood/symptom check-ins, consults the RAG-powered AI Virtual Caregiver, responds to alerts (`Seeking Help` / `Ignore`), exports clinic PDFs, and invites/revokes view-only caregivers.
2. **Designated Caregiver (Family Member / Trusted Guardian — React Web Dashboard)**
   - Strictly **view-only** access scoped to actively linked primary users via expiring pairing codes.
   - Monitors 6 core health metrics, daily/weekly/monthly trends vs. 30-day personal baseline, risk assessment history, missing/stale wearable data warnings, and alert history.
   - Can respond to alerts using **only** `Seeking Help` or `Ignore` (with repeated-ignore escalation warnings) and download authorized clinic summary PDFs.
   - Cannot edit primary user profiles, measurements, settings, or risk assessments, and cannot delete primary user data.
3. **System Administrator (Technical Personnel — Non-PHI Admin Console)**
   - Monitors FastAPI uptime, PostgreSQL 16 availability, `pgvector` index status, and anonymized security audit logs (`contains_phi = false`), and handles account access support (lock/unlock/reset).
   - Strictly blocked from viewing individual health measurements, health profiles, AI chat transcripts, or mood/symptom entries.

## Core Mechanism & Clinical Safety Boundaries
- **6 Core Health Metrics**: Heart Rate (bpm), Blood Oxygen (SpO2 %), Blood Pressure (systolic/diastolic mmHg, manual home-cuff entry), Daily Steps, Stress Level (0–100), Sleep Duration (hours), plus optional ECG rhythm notes on compatible watches.
- **Rolling 30-Day Adaptive Personal Baseline**: Mean, median, and standard deviation per metric with automatic post-illness recalibration so transient illness (e.g., fever) does not permanently skew the healthy baseline. Shows `Building Personal Baseline` when fewer than 7 days of data exist.
- **Multi-Indicator Risk Classification**: Evaluates deviations against personal baseline + project reference ranges (Resting HR 60–90 bpm, SpO2 95–100%, Adult Sleep 6–9 hrs, Stress 0–100) + anomaly duration + daily alert frequency + Scikit-learn IsolationForest, with a **deterministic SpO2 < 95% -> High (Emergency) override** (unless contextualized by a documented respiratory baseline).
- **Mandatory Disclaimers**:
  1. **Hardware Limitation Disclaimer**: Consumer smartwatches are not certified by Malaysia's Medical Device Authority (MDA under KKM via SIRIM); readings are approximate and affected by device differences, movement, skin perfusion, SpO2 sensor accuracy, and battery condition.
  2. **Non-Diagnostic AI Disclaimer**: CareBeacon provides health awareness and wellness support; AI-generated information is not a medical diagnosis and must not replace advice from licensed healthcare professionals.
- **AI Virtual Caregiver (LangChain + pgvector)**: Context-aware English wellness guidance adjusted for Asian users and body builds, enforcing strict non-diagnostic guardrails (never diagnoses, prescribes, or adjusts medication dosages) and immediate Malaysian `999` / urgent clinic escalation on red-flag symptoms (chest pain, severe shortness of breath, severe dizziness, fainting).
- **Malaysian PDPA Alignment**: bcrypt password hashing, JWT access/refresh tokens, AES-256-GCM at-rest encryption for sensitive health profile fields, strict RBAC, rate limiting, and non-PHI audit logging.
