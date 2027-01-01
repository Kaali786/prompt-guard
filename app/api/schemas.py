from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

MAX_PROMPT_CHARS = 8000

class AnalyzeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")      # unknown fields are rejected
    prompt: str = Field(min_length=1, max_length=MAX_PROMPT_CHARS)
    # documents/web text the prompt refers to (for indirect injection)
    context_documents: list[Annotated[str, StringConstraints(max_length=20000)]] = Field(
        default_factory=list, max_length=10)
    session_id: str | None = Field(default=None, max_length=64)

class AnalyzeResponse(BaseModel):
    event_id: str
    decision: str
    risk_score: float
    categories: list[str]
    reasons: list[str]
    latency_ms: int
    detectors: dict = Field(default_factory=dict)
    combined_components: dict = Field(default_factory=dict)