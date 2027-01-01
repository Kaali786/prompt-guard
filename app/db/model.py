import uuid
from datetime import datetime, timezone
from sqlalchemy import DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.session import Base

def _now():
    return datetime.now(timezone.utc)

class SecurityEvent(Base):
    __tablename__ = "security_events"
    event_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, index=True)
    decision: Mapped[str] = mapped_column(String(12), index=True)
    risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    categories: Mapped[str] = mapped_column(String(255), default="")
    redacted_prompt: Mapped[str] = mapped_column(Text, default="")
    prompt_hash: Mapped[str] = mapped_column(String(64), default="")
    config_version: Mapped[str] = mapped_column(String(32), default="v0")
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)