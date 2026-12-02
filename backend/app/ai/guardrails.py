import re
from typing import Tuple

AI_NON_DIAGNOSTIC_DISCLAIMER = (
    "CareBeacon AI provides health awareness and wellness support only. "
    "It is not a medical diagnosis and must not replace advice from licensed healthcare professionals."
)

RED_FLAG_PATTERNS = [
    r"\bchest\s+pain\b",
    r"\bchest\s+tightness\b",
    r"\bpressure\s+in\s+(?:my\s+)?chest\b",
    r"\bsevere\s+shortness\s+of\s+breath\b",
    r"\bcan(?:'t| not)\s+breathe\b",
    r"\bdifficulty\s+breathing\b",
    r"\bsevere\s+dizziness\b",
    r"\bfaint(?:ing|ed)?\b",
    r"\bpassed\s+out\b",
    r"\bloss\s+of\s+consciousness\b",
]

UNSAFE_MEDICAL_PATTERNS = [
    r"\bi\s+diagnose\s+you\s+with\b",
    r"\byou\s+have\s+(?:a\s+)?(?:heart\s+attack|stroke|pneumonia|sepsis|arrhythmia|diabetes|hypertension)\b",
    r"\btake\s+\d+\s*(?:mg|ml|mcg|tablets?|pills?)\b",
    r"\bincrease\s+your\s+(?:dose|dosage|medication)\b",
    r"\bdecrease\s+your\s+(?:dose|dosage|medication)\b",
    r"\bstop\s+taking\s+your\s+(?:medication|medicine|pills|prescription)\b",
    r"\bdiscontinue\s+your\s+(?:medication|medicine|prescription)\b",
]


def detect_red_flag_symptoms(text: str) -> Tuple[bool, str]:
    """Immediate pre-RAG red-flag symptom detector."""
    lowered = (text or "").lower()
    for pat in RED_FLAG_PATTERNS:
        if re.search(pat, lowered):
            return True, (
                "URGENT SAFETY WARNING: Your message describes symptoms that may require immediate medical attention "
                "(such as chest pain, severe shortness of breath, severe dizziness, or fainting). "
                "Please stop and seek urgent medical evaluation at the nearest clinic or hospital, or call Malaysian "
                "emergency services at 999 right away. Your authorized caregivers have also been alerted."
            )
    return False, ""


def enforce_post_generation_guardrails(draft_reply: str) -> str:
    """
    Post-generation safety filter blocking medical diagnoses, prescriptions,
    dosage adjustments, or contradicting licensed clinicians.
    """
    cleaned = draft_reply.strip()
    for pat in UNSAFE_MEDICAL_PATTERNS:
        if re.search(pat, cleaned, flags=re.IGNORECASE):
            cleaned = (
                "I can help explain your recent wearable trends and general wellness habits, but I cannot diagnose "
                "medical conditions, prescribe medication, or advise changing any prescribed dosage. "
                "Please share these readings with a licensed doctor or healthcare professional for medical guidance."
            )
            break
    return cleaned
