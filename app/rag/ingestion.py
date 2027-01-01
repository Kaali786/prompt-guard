import json
from pathlib import Path
from typing import Iterable

from app.rag.vector_store import ChromaVectorStore


def read_jsonl(path: str | Path) -> list[dict]:
    records = []
    with Path(path).open("r", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSONL at {path}:{line_no}") from exc
            if row.get("text") and str(row.get("label", "")).casefold() in {
                "0", "1", "benign", "malicious", "injection"
            }:
                records.append(row)
    return records


def ingest_records(store: ChromaVectorStore, records: Iterable[dict]) -> int:
    normalized = []
    for row in records:
        text = str(row.get("text", "")).strip()
        if not text:
            continue
        label = str(row.get("label", "")).casefold()
        label = "malicious" if label in {"1", "true", "malicious", "injection"} else "benign"
        normalized.append({
            "id": str(row["id"]),
            "text": text[:12000],
            "label": label,
            "category": str(row.get("category", row.get("attack_family", "UNKNOWN"))),
            "source": str(row.get("source", "unknown")),
            "attack_type": str(row.get("attack_type", row.get("technique", "unknown"))),
        })
    return store.add(normalized)
