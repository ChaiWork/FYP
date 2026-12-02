import json
from typing import Any, Dict, Optional
from sqlalchemy.orm import Session
from app.models import AuditLog

PHI_FORBIDDEN_KEYS = {
    "heart_rate",
    "spo2",
    "systolic",
    "diastolic",
    "blood_pressure",
    "steps",
    "stress",
    "sleep",
    "symptom",
    "mood",
    "chat",
    "age",
    "sex",
    "chronic_condition",
    "emergency_contact",
}


def record_audit_event(
    db: Session,
    event_type: str,
    actor_id: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> AuditLog:
    """Writes a strictly non-PHI security/system audit event."""
    clean_meta: Dict[str, Any] = {}
    if metadata:
        for k, v in metadata.items():
            if k.lower() not in PHI_FORBIDDEN_KEYS:
                clean_meta[k] = v

    entry = AuditLog(
        actor_id=actor_id,
        event_type=event_type,
        metadata_json=json.dumps(clean_meta, default=str),
        contains_phi=False,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry
