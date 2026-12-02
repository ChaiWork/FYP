from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, EmailStr, Field


# --- Auth & User ---
class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    role: Literal["PRIMARY", "CAREGIVER"] = "PRIMARY"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    reset_code: str
    new_password: str = Field(..., min_length=8, max_length=128)


class DisclaimerAckRequest(BaseModel):
    non_mda_disclaimer_ack: bool
    ai_disclaimer_ack: bool


class UserResponse(BaseModel):
    id: str
    full_name: str
    email: EmailStr
    role: str
    account_status: str
    non_mda_disclaimer_ack: bool
    non_mda_ack_at: Optional[datetime] = None
    ai_disclaimer_ack: bool
    ai_ack_at: Optional[datetime] = None
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserResponse


# --- Health Profile ---
class HealthProfileUpdate(BaseModel):
    age: int = Field(..., ge=13, le=120)
    sex: Literal["Male", "Female", "Other"]
    chronic_condition: Literal["NONE", "DIABETES_MELLITUS", "HYPERTENSION", "DYSLIPIDEMIA"] = "NONE"
    documented_respiratory_baseline: bool = False
    emergency_contact: str = Field(..., min_length=3, max_length=255)


class HealthProfileResponse(BaseModel):
    user_id: str
    age: int
    sex: str
    chronic_condition: str
    documented_respiratory_baseline: bool
    emergency_contact: str
    updated_at: datetime


# --- Caregiver Linking ---
class PairingCodeResponse(BaseModel):
    link_id: str
    pairing_code: str
    expires_at: datetime
    permission: str = "VIEW_ONLY"


class RedeemPairingRequest(BaseModel):
    pairing_code: str = Field(..., min_length=4, max_length=16)


class CaregiverLinkResponse(BaseModel):
    id: str
    primary_user_id: str
    primary_user_name: Optional[str] = None
    caregiver_id: Optional[str] = None
    caregiver_name: Optional[str] = None
    caregiver_email: Optional[str] = None
    pairing_code: str
    expires_at: datetime
    permission: str
    is_active: bool
    created_at: datetime
    revoked_at: Optional[datetime] = None


# --- Telemetry & Manual BP ---
class TelemetryRecordIn(BaseModel):
    client_record_id: str = Field(..., min_length=1, max_length=128)
    recorded_at: datetime
    heart_rate_bpm: Optional[float] = Field(None, ge=20, le=260)
    spo2_percent: Optional[float] = Field(None, ge=40, le=100)
    systolic_bp: Optional[int] = Field(None, ge=50, le=280)
    diastolic_bp: Optional[int] = Field(None, ge=30, le=180)
    step_count: Optional[int] = Field(None, ge=0, le=200000)
    stress_score: Optional[float] = Field(None, ge=0, le=100)
    sleep_duration_hrs: Optional[float] = Field(None, ge=0, le=24)
    ecg_rhythm_flag: Optional[str] = Field(None, max_length=64)
    device_source: str = Field("health_connect", max_length=64)
    watch_brand: Optional[str] = Field(None, max_length=64)
    battery_percent: Optional[int] = Field(None, ge=0, le=100)
    is_demo_data: bool = False


class TelemetryBatchIn(BaseModel):
    records: List[TelemetryRecordIn]


class ManualBloodPressureIn(BaseModel):
    systolic_bp: int = Field(..., ge=60, le=260)
    diastolic_bp: int = Field(..., ge=40, le=160)
    recorded_at: Optional[datetime] = None
    device_source: str = "manual_home_cuff"


class GoogleFitSyncIn(BaseModel):
    access_token: str = Field(..., min_length=10)
    days: int = Field(7, ge=1, le=30)


class TelemetryRecordOut(BaseModel):
    id: str
    user_id: str
    client_record_id: str
    recorded_at: datetime
    heart_rate_bpm: Optional[float] = None
    spo2_percent: Optional[float] = None
    systolic_bp: Optional[int] = None
    diastolic_bp: Optional[int] = None
    step_count: Optional[int] = None
    stress_score: Optional[float] = None
    sleep_duration_hrs: Optional[float] = None
    ecg_rhythm_flag: Optional[str] = None
    device_source: str
    watch_brand: Optional[str] = None
    battery_percent: Optional[int] = None
    is_artifact_filtered: bool
    is_demo_data: bool


class SyncStatusOut(BaseModel):
    last_sync_at: Optional[datetime] = None
    hours_since_last_sync: Optional[float] = None
    is_stale: bool
    connection_status: str
    total_records: int
    demo_records: int


# --- Baselines ---
class BaselineOut(BaseModel):
    metric: str
    rolling_window_days: int
    mean: Optional[float] = None
    median: Optional[float] = None
    std_dev: Optional[float] = None
    sample_count: int
    distinct_days: int
    status: str
    last_recalibrated_at: Optional[datetime] = None
    updated_at: datetime


# --- Risk Assessment ---
class RiskAssessmentOut(BaseModel):
    id: str
    user_id: str
    risk_level: str
    triggering_metrics: List[str]
    anomaly_duration_hrs: float
    daily_alert_count: int
    spo2_critical_flag: bool
    ml_anomaly_score: Optional[float] = None
    explanation_text: str
    evaluated_at: datetime


# --- Check-ins ---
class CheckInCreate(BaseModel):
    mood_tag: Optional[str] = Field(None, max_length=48)
    symptom_tags: List[str] = Field(default_factory=list)
    free_text_note: Optional[str] = Field(None, max_length=1000)


class CheckInOut(BaseModel):
    id: str
    user_id: str
    mood_tag: Optional[str] = None
    symptom_tags: List[str]
    free_text_note: Optional[str] = None
    has_red_flag_symptom: bool
    logged_at: datetime
    emergency_advisory: Optional[str] = None


# --- AI Virtual Caregiver ---
class AiChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)


class AiChatResponse(BaseModel):
    reply: str
    is_emergency_escalation: bool
    emergency_number: Optional[str] = None
    disclaimer: str
    retrieved_context_count: int
    created_at: datetime


class ChatMessageOut(BaseModel):
    id: str
    sender: str
    content: str
    is_emergency_escalation: bool
    created_at: datetime


# --- Alerts ---
class FcmTokenIn(BaseModel):
    fcm_token: str = Field(..., min_length=8, max_length=512)
    platform: Literal["android", "web"] = "android"


class AlertResponseIn(BaseModel):
    response_type: Literal["SEEKING_HELP", "IGNORE"]


class AlertOut(BaseModel):
    id: str
    user_id: str
    assessment_id: Optional[str] = None
    alert_type: str
    risk_severity: str
    message: str
    status: str
    response_type: str
    responded_by_actor_id: Optional[str] = None
    responded_at: Optional[datetime] = None
    consecutive_ignore_count: int
    escalation_required: bool
    created_at: datetime


# --- Reports ---
class ReportGenerateIn(BaseModel):
    user_id: Optional[str] = None
    days: Optional[int] = Field(None, ge=1, le=90)
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None


class ReportOut(BaseModel):
    id: str
    user_id: str
    generated_by_user_id: Optional[str] = None
    date_range_start: datetime
    date_range_end: datetime
    includes_non_mda_header: bool
    created_at: datetime


# --- Admin ---
class AdminStatusUpdateIn(BaseModel):
    account_status: Literal["ACTIVE", "LOCKED", "SUSPENDED"]


class AdminUserOut(BaseModel):
    id: str
    full_name: str
    email: str
    role: str
    account_status: str
    created_at: datetime


class AuditLogOut(BaseModel):
    id: str
    actor_id: Optional[str] = None
    event_type: str
    timestamp: datetime
    metadata: Dict[str, Any]
    contains_phi: bool
