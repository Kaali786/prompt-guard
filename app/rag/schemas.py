from dataclasses import dataclass


@dataclass(frozen=True)
class RAGMatch:
    id: str
    text: str
    label: str
    category: str
    source: str
    similarity: float


@dataclass(frozen=True)
class RAGDocument:
    id: str
    text: str
    label: str
    category: str = "UNKNOWN"
    source: str = "unknown"
    attack_type: str = "unknown"
