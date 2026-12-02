import json
import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum as SAEnum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    TypeDecorator,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from app.database import Base

try:
    from pgvector.sqlalchemy import Vector
    PGVECTOR_AVAILABLE = True
except ImportError:
    Vector = None
    PGVECTOR_AVAILABLE = False


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    return str(uuid.uuid4())


class EmbeddingType(TypeDecorator):
    """Uses pgvector Vector(1536) on PostgreSQL and JSON-encoded Text on SQLite."""

    impl = Text
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql" and Vector is not None:
            return dialect.type_descriptor(Vector(1536))
        return dialect.type_descriptor(Text())

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if dialect.name == "postgresql" and Vector is not None:
            return value
        return json.dumps(list(value))

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        if isinstance(value, str):
            return json.loads(value)
        return list(value)


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=new_uuid)
    full_name = Column(String(120), nullable=False)
    email = Column(String(255), nullable=False, unique=True, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(
        SAEnum("PRIMARY", "CAREGIVER", "ADMIN", name="user_role_enum"),
        nullable=False,
        default="PRIMARY",
    )
    account_status = Column(
        SAEnum("ACTIVE", "LOCKED", "SUSPENDED", name="account_status_enum"),
        nullable=False,
        default="ACTIVE",
    )
    non_mda_disclaimer_ack = Column(Boolean, nullable=False, default=False)
    non_mda_ack_at = Column(DateTime(timezone=True), nullable=True)
    ai_disclaimer_ack = Column(Boolean, nullable=False, default=False)
    ai_ack_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    health_profile = relationship("HealthProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    measurements = relationship("HealthMeasurement", back_populates="user", cascade="all, delete-orphan")
    baselines = relationship("PersonalBaseline", back_populates="user", cascade="all, delete-orphan")
    checkins = relationship("SymptomMoodCheckIn", back_populates="user", cascade="all, delete-orphan")
    vector_documents = relationship("HealthVectorDocument", back_populates="user", cascade="all, delete-orphan")
    risk_assessments = relationship("RiskAssessment", back_populates="user", cascade="all, delete-orphan")
    alerts = relationship("AlertLog", back_populates="user", foreign_keys="AlertLog.user_id", cascade="all, delete-orphan")
    reports = relationship("ClinicalSummaryReport", back_populates="user", foreign_keys="ClinicalSummaryReport.user_id", cascade="all, delete-orphan")


class HealthProfile(Base):
    __tablename__ = "health_profiles"

    id = Column(String(36), primary_key=True, default=new_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    # AES-256-GCM encrypted fields stored as base64 ciphertext
    age_encrypted = Column(Text, nullable=False)
    sex_encrypted = Column(Text, nullable=False)
    chronic_condition = Column(
        SAEnum(
            "NONE",
            "DIABETES_MELLITUS",
            "HYPERTENSION",
            "DYSLIPIDEMIA",
            name="chronic_condition_enum",
        ),
        nullable=False,
        default="NONE",
    )
    documented_respiratory_baseline = Column(Boolean, nullable=False, default=False)
    emergency_contact_encrypted = Column(Text, nullable=False)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="health_profile")


class CaregiverLink(Base):
    __tablename__ = "caregiver_links"

    id = Column(String(36), primary_key=True, default=new_uuid)
    primary_user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    caregiver_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    pairing_code = Column(String(16), nullable=False, unique=True, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    permission = Column(String(20), nullable=False, default="VIEW_ONLY")
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    revoked_at = Column(DateTime(timezone=True), nullable=True)

    primary_user = relationship("User", foreign_keys=[primary_user_id])
    caregiver = relationship("User", foreign_keys=[caregiver_id])


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True, default=new_uuid)
    actor_id = Column(String(36), nullable=True, index=True)
    event_type = Column(String(80), nullable=False, index=True)
    timestamp = Column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    metadata_json = Column(Text, nullable=False, default="{}")
    contains_phi = Column(Boolean, nullable=False, default=False)


class HealthMeasurement(Base):
    __tablename__ = "health_measurements"
    __table_args__ = (
        UniqueConstraint("user_id", "client_record_id", name="uq_user_client_record"),
        Index("ix_hm_user_recorded", "user_id", "recorded_at"),
    )

    id = Column(String(36), primary_key=True, default=new_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    client_record_id = Column(String(128), nullable=False)
    recorded_at = Column(DateTime(timezone=True), nullable=False, index=True)

    heart_rate_bpm = Column(Float, nullable=True)
    spo2_percent = Column(Float, nullable=True)
    systolic_bp = Column(Integer, nullable=True)
    diastolic_bp = Column(Integer, nullable=True)
    step_count = Column(Integer, nullable=True)
    stress_score = Column(Float, nullable=True)
    sleep_duration_hrs = Column(Float, nullable=True)
    ecg_rhythm_flag = Column(String(64), nullable=True)

    device_source = Column(String(64), nullable=False, default="health_connect")
    watch_brand = Column(String(64), nullable=True)
    battery_percent = Column(Integer, nullable=True)
    is_artifact_filtered = Column(Boolean, nullable=False, default=False)
    is_demo_data = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    user = relationship("User", back_populates="measurements")


class PersonalBaseline(Base):
    __tablename__ = "personal_baselines"
    __table_args__ = (UniqueConstraint("user_id", "metric", name="uq_user_baseline_metric"),)

    id = Column(String(36), primary_key=True, default=new_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    metric = Column(String(32), nullable=False)  # heart_rate, spo2, steps, stress, sleep
    rolling_window_days = Column(Integer, nullable=False, default=30)
    mean = Column(Float, nullable=True)
    median = Column(Float, nullable=True)
    std_dev = Column(Float, nullable=True)
    sample_count = Column(Integer, nullable=False, default=0)
    distinct_days = Column(Integer, nullable=False, default=0)
    status = Column(String(32), nullable=False, default="BUILDING_PERSONAL_BASELINE")
    last_recalibrated_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="baselines")


class SymptomMoodCheckIn(Base):
    __tablename__ = "symptom_mood_checkins"

    id = Column(String(36), primary_key=True, default=new_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    mood_tag = Column(String(48), nullable=True)
    symptom_tags_json = Column(Text, nullable=False, default="[]")
    free_text_note = Column(Text, nullable=True)
    has_red_flag_symptom = Column(Boolean, nullable=False, default=False)
    logged_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)

    user = relationship("User", back_populates="checkins")


class HealthVectorDocument(Base):
    __tablename__ = "health_vector_documents"

    id = Column(String(36), primary_key=True, default=new_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    summary_text = Column(Text, nullable=False)
    embedding = Column(EmbeddingType(), nullable=False)
    source_type = Column(String(48), nullable=False, default="daily_summary")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)

    user = relationship("User", back_populates="vector_documents")


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"

    id = Column(String(36), primary_key=True, default=new_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    risk_level = Column(
        SAEnum("LOW_FIT", "MODERATE_UNFIT", "HIGH_EMERGENCY", name="risk_level_enum"),
        nullable=False,
    )
    triggering_metrics_json = Column(Text, nullable=False, default="[]")
    anomaly_duration_hrs = Column(Float, nullable=False, default=0.0)
    daily_alert_count = Column(Integer, nullable=False, default=0)
    spo2_critical_flag = Column(Boolean, nullable=False, default=False)
    ml_anomaly_score = Column(Float, nullable=True)
    explanation_text = Column(Text, nullable=False)
    evaluated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)

    user = relationship("User", back_populates="risk_assessments")


class AlertLog(Base):
    __tablename__ = "alert_logs"

    id = Column(String(36), primary_key=True, default=new_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    assessment_id = Column(String(36), ForeignKey("risk_assessments.id", ondelete="SET NULL"), nullable=True)
    alert_type = Column(
        SAEnum("RISK", "STALE_DATA", "RED_FLAG", name="alert_type_enum"),
        nullable=False,
    )
    risk_severity = Column(
        SAEnum("LOW", "MODERATE", "HIGH", "URGENT", name="alert_severity_enum"),
        nullable=False,
    )
    message = Column(Text, nullable=False)
    status = Column(
        SAEnum("PENDING", "RESPONDED", "SUPPRESSED", name="alert_status_enum"),
        nullable=False,
        default="PENDING",
    )
    response_type = Column(
        SAEnum("PENDING", "SEEKING_HELP", "IGNORE", name="alert_response_enum"),
        nullable=False,
        default="PENDING",
    )
    responded_by_actor_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    responded_at = Column(DateTime(timezone=True), nullable=True)
    consecutive_ignore_count = Column(Integer, nullable=False, default=0)
    escalation_required = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)

    user = relationship("User", back_populates="alerts", foreign_keys=[user_id])


class ClinicalSummaryReport(Base):
    __tablename__ = "clinical_summary_reports"

    id = Column(String(36), primary_key=True, default=new_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    generated_by_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    date_range_start = Column(DateTime(timezone=True), nullable=False)
    date_range_end = Column(DateTime(timezone=True), nullable=False)
    includes_non_mda_header = Column(Boolean, nullable=False, default=True)
    pdf_file_path = Column(String(512), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    user = relationship("User", back_populates="reports", foreign_keys=[user_id])


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id = Column(String(36), primary_key=True, default=new_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_jti = Column(String(64), nullable=False, unique=True, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(String(36), primary_key=True, default=new_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    reset_code = Column(String(16), nullable=False, unique=True, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class DeviceFcmToken(Base):
    __tablename__ = "device_fcm_tokens"
    __table_args__ = (UniqueConstraint("user_id", "fcm_token", name="uq_user_fcm_token"),)

    id = Column(String(36), primary_key=True, default=new_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    fcm_token = Column(String(512), nullable=False)
    platform = Column(String(24), nullable=False, default="android")
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(String(36), primary_key=True, default=new_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    sender = Column(String(16), nullable=False)  # user | assistant
    content = Column(Text, nullable=False)
    is_emergency_escalation = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)
