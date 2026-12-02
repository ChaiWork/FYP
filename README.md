# CareBeacon — AI-Based Wearable Health Monitoring System

CareBeacon is an AI-based wearable health monitoring platform built for older adults living independently in Malaysia and their remote family caregivers. It connects a **Flutter 3.x Android mobile application** (with **Android Health Connect** and **Google Fit** integration + SQLite offline caching) and a **React + Tailwind CSS Caregiver & Admin web portal** to a unified **Python 3.12 + FastAPI** backend backed by **PostgreSQL 16 + pgvector**.

---

## Demo Accounts (Pre-seeded on Backend Startup)

| Role | Email | Password | Portal |
|---|---|---|---|
| **Primary User** | `ahmad.rahman@carebeacon.demo` | `CareBeacon123!` | Flutter Mobile App |
| **Designated Caregiver** | `aisyah.rahman@carebeacon.demo` | `CareBeacon123!` | React Web Portal (`http://localhost:5173`) |
| **System Administrator** | `admin@carebeacon.demo` | `AdminBeacon123!` | React Admin Console (`/admin`) |

- Demo pairing code linking Aisyah (view-only) to Ahmad: `DEMO2026`.
- All seeded sample records are explicitly flagged `is_demo_data = true`.
- Demonstration Scenarios A (Low/Fit), B (Moderate/Unfit), and C (High/Emergency SpO2 < 95%) can be triggered from the mobile dashboard or `POST /api/v1/demo/scenario/{A|B|C}`.

---

## Required Software
- **Python 3.12+**
- **Node.js 20+** & **npm**
- **Flutter 3.x** & **Android SDK (API 28+ / Android 9.0+)**
- **Docker Desktop** (for PostgreSQL 16 + `pgvector`) or a local PostgreSQL 16 server with `pgvector` installed.

---

## 1. Database & Full-Stack Startup (Docker Compose)

```bash
# Start PostgreSQL 16 + pgvector, FastAPI backend, and React web portal
docker compose up --build
```
- FastAPI Backend & Swagger Docs: `http://localhost:8000/docs`
- React Caregiver Web Portal: `http://localhost:5173`

---

## 2. Local Development Setup

### A. Backend (FastAPI + PostgreSQL 16 / pgvector)
```bash
cd backend
cp .env.example .env
# Edit .env with your PostgreSQL URL, JWT_SECRET_KEY, ENCRYPTION_KEY, LLM_API_KEY (optional), and FIREBASE_CREDENTIALS_PATH (optional)

python -m venv .venv
# Windows:
.venv\Scripts\activate
pip install -r requirements.txt

# Run Alembic migrations (when PostgreSQL + pgvector is running)
alembic upgrade head

# Start FastAPI
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### B. Caregiver & Admin Website (React + Tailwind + Recharts)
```bash
cd web
cp .env.example .env
npm install
npm run dev
```
Open `http://localhost:5173`.

### C. Mobile Application (Flutter 3.x / Android 9.0+)
```bash
cd mobile
cp .env.example .env
flutter pub get
flutter run --dart-define=CAREBEACON_API_URL=http://10.0.2.2:8000
```
> For a physical Android device on the same Wi-Fi, pass your PC's LAN IP instead of `10.0.2.2`.

---

## 3. External Integrations Configuration

### Android Health Connect & Google Fit
- **Health Connect**: Android 14+ includes Health Connect built-in; Android 9–13 devices must install **Health Connect by Google** from Google Play. Permissions (`READ_HEART_RATE`, `READ_RESTING_HEART_RATE`, `READ_OXYGEN_SATURATION`, `READ_STEPS`, `READ_SLEEP`, `READ_BLOOD_PRESSURE`) are declared in `mobile/android/app/src/main/AndroidManifest.xml`.
- **Google Fit**: Supported both via Health Connect's Google Fit sync bridge and directly via OAuth2 (`POST /api/v1/telemetry/google-fit/sync`). Configure an Android OAuth 2.0 Client ID in Google Cloud Console with the Fitness API enabled (`GOOGLE_FIT_CLIENT_ID` / `GOOGLE_FIT_CLIENT_SECRET`).

### Firebase Cloud Messaging (FCM)
1. Create a Firebase project and download `google-services.json` into `mobile/android/app/google-services.json`.
2. Download a Firebase Admin SDK service account JSON and set `FIREBASE_CREDENTIALS_PATH` in `backend/.env`.
3. When unconfigured, CareBeacon logs push payloads cleanly without blocking risk assessments or alert persistence.

### AI Virtual Caregiver (LangChain + pgvector)
- Set `LLM_API_KEY`, `LLM_BASE_URL`, and `LLM_MODEL` in `backend/.env` to connect any OpenAI-compatible LLM.
- When `LLM_API_KEY` is omitted, CareBeacon uses a deterministic, non-fabricated grounded wellness summary fallback for offline academic demonstrations.

---

## 4. Running Automated Tests

```bash
# Backend (FastAPI, RBAC, Risk Engine, AI Guardrails, Alerts, PDF)
cd backend
.venv\Scripts\python.exe -m pytest -v

# Web (TypeScript + Vite production build)
cd web
npm run build

# Mobile (Flutter static analysis + widget tests)
cd mobile
flutter analyze
flutter test
```
