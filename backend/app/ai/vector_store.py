import hashlib
import math
from typing import List, Optional, Tuple
import numpy as np
from sqlalchemy.orm import Session
from app.config import get_settings
from app.models import HealthVectorDocument

EMBEDDING_DIM = 1536


def generate_embedding(text: str) -> List[float]:
    """
    Generates a 1536-dim embedding. Uses OpenAI-compatible embeddings when LLM_API_KEY
    is configured, and falls back to a deterministic normalized hash-projection vector
    for offline/academic demo environments without external API keys.
    """
    settings = get_settings()
    if settings.LLM_API_KEY:
        try:
            from langchain_openai import OpenAIEmbeddings
            embedder = OpenAIEmbeddings(
                api_key=settings.LLM_API_KEY,
                base_url=settings.LLM_BASE_URL,
                model=settings.EMBEDDING_MODEL,
            )
            vec = embedder.embed_query(text)
            if len(vec) == EMBEDDING_DIM:
                return vec
        except Exception:
            pass

    # Deterministic 1536-dim bag-of-words + n-gram hash projection (offline fallback)
    vec = np.zeros(EMBEDDING_DIM, dtype=np.float32)
    tokens = text.lower().split()
    for tok in tokens:
        digest = hashlib.sha256(tok.encode("utf-8")).digest()
        idx = int.from_bytes(digest[:4], "big") % EMBEDDING_DIM
        sign = 1.0 if (digest[4] % 2 == 0) else -1.0
        vec[idx] += sign
    norm = float(np.linalg.norm(vec))
    if norm > 0:
        vec = vec / norm
    return vec.tolist()


def index_health_document(db: Session, user_id: str, summary_text: str, source_type: str = "daily_summary") -> HealthVectorDocument:
    embedding = generate_embedding(summary_text)
    doc = HealthVectorDocument(
        user_id=user_id,
        summary_text=summary_text,
        embedding=embedding,
        source_type=source_type,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


def search_similar_documents(db: Session, user_id: str, query: str, limit: int = 5) -> List[Tuple[HealthVectorDocument, float]]:
    """
    Retrieves top-k personal HealthVectorDocuments for the user.
    Uses pgvector cosine distance on PostgreSQL and NumPy cosine similarity on SQLite.
    """
    q_vec = generate_embedding(query)
    dialect_name = db.bind.dialect.name if db.bind is not None else "sqlite"

    if dialect_name == "postgresql":
        rows = (
            db.query(HealthVectorDocument)
            .filter(HealthVectorDocument.user_id == user_id)
            .order_by(HealthVectorDocument.embedding.cosine_distance(q_vec))
            .limit(limit)
            .all()
        )
        return [(r, 1.0) for r in rows]

    docs = (
        db.query(HealthVectorDocument)
        .filter(HealthVectorDocument.user_id == user_id)
        .order_by(HealthVectorDocument.created_at.desc())
        .limit(60)
        .all()
    )
    q_arr = np.array(q_vec, dtype=np.float32)
    q_norm = float(np.linalg.norm(q_arr)) or 1.0

    scored: List[Tuple[HealthVectorDocument, float]] = []
    for d in docs:
        d_arr = np.array(d.embedding, dtype=np.float32)
        d_norm = float(np.linalg.norm(d_arr)) or 1.0
        sim = float(np.dot(q_arr, d_arr) / (q_norm * d_norm))
        if math.isnan(sim):
            sim = 0.0
        scored.append((d, sim))

    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:limit]
