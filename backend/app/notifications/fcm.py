import logging
import os
from typing import Dict, List
from app.config import get_settings

logger = logging.getLogger("carebeacon.fcm")
_firebase_initialized = False


def _ensure_firebase_init() -> bool:
    global _firebase_initialized
    if _firebase_initialized:
        return True
    creds_path = get_settings().FIREBASE_CREDENTIALS_PATH
    if not creds_path or not os.path.exists(creds_path):
        return False
    try:
        import firebase_admin
        from firebase_admin import credentials

        if not firebase_admin._apps:
            cred = credentials.Certificate(creds_path)
            firebase_admin.initialize_app(cred)
        _firebase_initialized = True
        return True
    except Exception as exc:
        logger.warning("Firebase Admin initialization failed (non-fatal): %s", exc)
        return False


def send_fcm_push(tokens: List[str], title: str, body: str, data: Dict[str, str] | None = None) -> Dict:
    """
    Dispatches push notifications via Firebase Cloud Messaging.
    Notification failures never block risk assessment persistence.
    """
    if not tokens:
        return {"sent": 0, "status": "no_tokens"}

    if not _ensure_firebase_init():
        logger.info("[FCM Demo/Unconfigured] Would send '%s' to %d token(s): %s", title, len(tokens), body)
        return {"sent": 0, "status": "fcm_not_configured_logged"}

    try:
        from firebase_admin import messaging

        msg = messaging.MulticastMessage(
            notification=messaging.Notification(title=title, body=body),
            data=data or {},
            tokens=tokens,
        )
        resp = messaging.send_each_for_multicast(msg)
        return {"sent": resp.success_count, "failed": resp.failure_count, "status": "dispatched"}
    except Exception as exc:
        logger.error("FCM dispatch error (non-fatal): %s", exc)
        return {"sent": 0, "status": f"error: {exc}"}
