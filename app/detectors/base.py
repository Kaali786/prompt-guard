from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class Evidence:
    """One piece of evidence from a detector. It is NOT a verdict by itself."""
    source: str                # which detector produced it, e.g. "rules"
    rule_id: str
    category: str
    weight: float              # points (0-100) this evidence contributes
    location: str = "prompt"   # prompt | decoded | document
    note: str = ""


@dataclass
class DetectorResult:
    detector: str
    score: float               # 0-100
    categories: list[str] = field(default_factory=list)
    evidence: list[Evidence] = field(default_factory=list)
    timed_out: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)


class Detector(ABC):
    """Rules, RAG, TF-IDF and the fine-tuned model will all follow this shape."""
    name: str = "detector"
    version: str = "0"

    @abstractmethod
    def analyze(self, ctx) -> DetectorResult:
        ...