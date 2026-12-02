# CareBeacon — REST API Reference (`docs/API_REFERENCE.md`)

Interactive OpenAPI / Swagger documentation is served automatically at `/docs` when FastAPI is running.

| Group | Method & Path | Role | Purpose |
|---|---|---|---|
| **Auth** | `POST /api/v1/auth/register` | Public | Register `PRIMARY` or `CAREGIVER` account |
| | `POST /api/v1/auth/login` | Public | Authenticate & issue JWT access/refresh tokens |
| | `POST /api/v1/auth/refresh` | Public | Rotate refresh token |
| | `POST /api/v1/auth/logout` | Any | Revoke refresh token |
| | `POST /api/v1/auth/forgot-password` | Public | Issue password reset code |
| | `POST /api/v1/auth/reset-password` | Public | Reset password with code |
| | `POST /api/v1/auth/acknowledge-disclaimers` | Any | Record Non-MDA & Non-Diagnostic AI acks |
| | `GET /api/v1/auth/me` | Any | Current authenticated user |
| **Profile** | `GET /api/v1/profile` | Primary / Linked Caregiver | Retrieve decrypted health profile |
| | `PUT /api/v1/profile` | Primary only | Create/update AES-256 encrypted health profile |
| **Caregiver** | `POST /api/v1/caregiver/invite` | Primary only | Generate expiring `VIEW_ONLY` pairing code |
| | `POST /api/v1/caregiver/link` | Caregiver only | Redeem pairing code |
| | `GET /api/v1/caregiver/links` | Primary / Caregiver | List active links |
| | `DELETE /api/v1/caregiver/links/{link_id}` | Primary only | Immediately revoke caregiver access |
| **Telemetry** | `POST /api/v1/telemetry/sync` | Primary only | Idempotent batch sync from Health Connect / SQLite |
| | `POST /api/v1/telemetry/google-fit/sync` | Primary only | Sync via Google Fit REST API (`dataset:aggregate`) |
| | `POST /api/v1/telemetry/blood-pressure` | Primary only | Log manual home-cuff BP |
| | `GET /api/v1/telemetry/latest` | Primary / Linked Caregiver | Latest 6 core metrics |
| | `GET /api/v1/telemetry/history` | Primary / Linked Caregiver | Daily/weekly/monthly history |
| | `GET /api/v1/telemetry/sync-status` | Primary / Linked Caregiver | Stale-data & sync freshness |
| **Baseline** | `GET /api/v1/baseline` | Primary / Linked Caregiver | Rolling 30-day baselines |
| | `POST /api/v1/baseline/recalibrate-recovery` | Primary only | Post-illness baseline recalibration |
| **Risk** | `POST /api/v1/risk/evaluate` | Primary only | Run multi-indicator risk engine |
| | `GET /api/v1/risk/current` | Primary / Linked Caregiver | Latest risk assessment |
| | `GET /api/v1/risk/history` | Primary / Linked Caregiver | Risk classification history |
| **AI** | `POST /api/v1/ai/chat` | Primary only | RAG Virtual Caregiver + 999 red-flag check |
| | `POST /api/v1/ai/chat/stream` | Primary only | SSE streaming Virtual Caregiver |
| | `GET /api/v1/ai/history` / `DELETE` | Primary only | View or clear chat history |
| **Check-ins** | `POST /api/v1/checkins` / `GET` | Primary / Linked Caregiver (read) | Optional mood & symptom check-ins |
| **Alerts** | `GET /api/v1/alerts` | Primary / Linked Caregiver | Alert history |
| | `PATCH /api/v1/alerts/{id}/respond` | Primary / Linked Caregiver | Record `SEEKING_HELP` or `IGNORE` |
| | `POST /api/v1/alerts/fcm-token` | Any | Register device FCM push token |
| **Reports** | `POST /api/v1/reports/generate` | Primary / Linked Caregiver | Generate clinic summary PDF |
| | `GET /api/v1/reports/{id}/download` | Primary / Linked Caregiver | Download authorized PDF |
| **Admin** | `GET /api/v1/admin/system-health` | Admin only | Uptime, DB & pgvector status (No PHI) |
| | `GET /api/v1/admin/audit-logs` | Admin only | Anonymized security audit logs |
| | `GET /api/v1/admin/users` | Admin only | Account list (No PHI) |
| | `PATCH /api/v1/admin/users/{id}/status` | Admin only | Lock/unlock/suspend account |
| **Demo** | `POST /api/v1/demo/seed` | Public (dev) | Seed demo accounts & 30-day data |
| | `POST /api/v1/demo/scenario/{A\|B\|C}` | Primary only | Trigger Scenario A, B, or C |
