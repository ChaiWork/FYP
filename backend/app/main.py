from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.middleware.rate_limit import RateLimitMiddleware
from app.routers import admin, ai_chat, alerts, auth, baseline, caregiver, checkins, demo, profile, reports, risk, telemetry
from app.services.seed_service import seed_demo_environment

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if engine.dialect.name == "postgresql":
        with engine.begin() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(bind=engine)
    if settings.AUTO_SEED_DEMO:
        db = SessionLocal()
        try:
            seed_demo_environment(db)
        finally:
            db.close()
    yield


app = FastAPI(
    title="CareBeacon API",
    description="AI-Based Wearable Health Monitoring System — FastAPI + PostgreSQL/pgvector Backend",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RateLimitMiddleware, max_requests=120, window_seconds=60)

app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(caregiver.router)
app.include_router(telemetry.router)
app.include_router(baseline.router)
app.include_router(risk.router)
app.include_router(ai_chat.router)
app.include_router(checkins.router)
app.include_router(alerts.router)
app.include_router(reports.router)
app.include_router(admin.router)
app.include_router(demo.router)


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "service": settings.APP_NAME}
