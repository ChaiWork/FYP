# CareBeacon — System Architecture (`docs/ARCHITECTURE.md`)

## 1. High-Level Architecture
CareBeacon unifies two client applications over a single FastAPI REST backend and PostgreSQL 16 + `pgvector` database:

- **Primary User Mobile App (`mobile/`, Flutter 3.x, Android 9.0+ / API 28+)**:
  - Collects smartwatch telemetry via **Android Health Connect** and **Google Fit**.
  - Persists up to 7+ days of telemetry locally in **SQLite** (`LocalDbService`) and automatically synchronizes queued records via `SyncManager` within seconds of connectivity restoration using idempotent `client_record_id` keys.
  - Supports manual home-cuff blood pressure entry, optional mood/symptom check-ins, RAG AI Virtual Caregiver chat, caregiver invitation/revocation, and clinic PDF export.
- **Caregiver & Admin Web Portal (`web/`, React + TypeScript + Tailwind CSS + Recharts)**:
  - Strictly **view-only** dashboard for linked caregivers (plus `Seeking Help` / `Ignore` alert response buttons and clinic PDF downloads).
  - Non-PHI **System Administrator Console** (`/admin`) for service uptime, PostgreSQL/`pgvector` health, anonymized audit logs, and account lock/unlock support.
- **Backend (`backend/`, Python 3.12 + FastAPI)**:
  - **Security & PDPA Controls**: `bcrypt` password hashing, JWT access/refresh tokens with revocation, AES-256-GCM encryption at rest for sensitive `HealthProfile` fields, sliding-window rate limiting, strict RBAC (`PRIMARY`, `CAREGIVER`, `ADMIN`), and `AuditLog(contains_phi=False)`.
  - **Telemetry & Baseline Pipeline**: Pandas/NumPy artifact & low-battery (`<10%`) filtering -> rolling 30-day `PersonalBaseline` (mean, median, SD) with `recalibrate_post_illness()` recovery handling.
  - **Multi-Indicator Risk Engine**: Evaluates latest readings against personal 30-day baselines + reference ranges (Resting HR 60–90 bpm, SpO2 95–100%, Sleep 6–9 hrs, Stress 0–100) + anomaly persistence + 24h alert frequency + Scikit-learn `IsolationForest`, with a deterministic **SpO2 < 95% -> High (Emergency)** override.
  - **AI Virtual Caregiver (LangChain + pgvector)**: Pre-RAG red-flag symptom detector (immediate Malaysian `999` escalation + urgent caregiver alert), pgvector cosine-similarity personal context retrieval, Asian user/body-build wellness grounding, and post-generation clinical safety guardrails.
  - **Alerting & PDF**: Cooldown-filtered Firebase Cloud Messaging (`FCM`) + repeated-ignore clinic intervention flagging + ReportLab clinic PDF generation.
