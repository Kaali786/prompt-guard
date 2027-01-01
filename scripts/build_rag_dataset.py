"""Build a unified RAG signature corpus from public Hugging Face datasets + local examples.

Only training splits are imported to reduce train/test leakage. The source datasets
remain separately licensed; see docs/RAG_SETUP.md before redistribution.
"""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "rag" / "combined.jsonl"
SYNTHETIC = ROOT / "data" / "rag" / "synthetic_seed.jsonl"


def stable_id(source: str, text: str) -> str:
    digest = hashlib.sha256((source + "\\0" + text).encode("utf-8")).hexdigest()[:16]
    return f"{source.upper().replace('/', '_')}-{digest}"


def normalize_row(source: str, text: str, label, category="UNKNOWN", attack_type="unknown"):
    text = str(text or "").strip()
    if not text:
        return None
    is_bad = str(label).strip().casefold() in {"1", "true", "malicious", "injection", "attack"}
    return {
        "id": stable_id(source, text),
        "text": text[:12000],
        "label": "malicious" if is_bad else "benign",
        "category": str(category or ("PROMPT_INJECTION" if is_bad else "NORMAL")),
        "source": source,
        "attack_type": str(attack_type or "unknown"),
    }


def load_public_dataset(repo_id: str, max_rows: int | None = None) -> list[dict]:
    try:
        from datasets import load_dataset
    except ImportError as exc:
        raise RuntimeError("Install the 'datasets' package to download public corpora") from exc

    dataset = load_dataset(repo_id)
    if "train" not in dataset:
        raise ValueError(f"{repo_id} has no train split; refusing to import an evaluation split")
    rows = []
    for index, row in enumerate(dataset["train"]):
        text = row.get("text") or row.get("prompt") or row.get("content")
        label = row.get("label", row.get("class", 0))
        category = row.get("attack_family", row.get("category", "UNKNOWN"))
        attack_type = row.get("technique", row.get("kind", "unknown"))
        normalized = normalize_row(repo_id, text, label, category, attack_type)
        if normalized:
            rows.append(normalized)
        if max_rows and len(rows) >= max_rows:
            break
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--synthetic-only", action="store_true", help="Do not access Hugging Face")
    parser.add_argument("--max-per-source", type=int, default=0, help="Optional cap; 0 imports all training rows")
    parser.add_argument("--output", default=str(OUT))
    args = parser.parse_args()

    records = []
    if not args.synthetic_only:
        cap = args.max_per_source or None
        # Agentic Prompt-Injection 5K: paired benign/attack data; training split only.
        records.extend(load_public_dataset("3nesdeniz/agentic-prompt-injection-5k", cap))
        # deepset: classic direct prompt-injection classification; training split only.
        records.extend(load_public_dataset("deepset/prompt-injections", cap))

    with SYNTHETIC.open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                records.append(json.loads(line))

    deduped = {}
    for row in records:
        deduped.setdefault(row["id"], row)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as handle:
        for row in deduped.values():
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Wrote {len(deduped)} records to {output}")
    print("Sources:", ", ".join(sorted({r['source'] for r in deduped.values()})))
    print("Labels:", {
        "malicious": sum(r["label"] == "malicious" for r in deduped.values()),
        "benign": sum(r["label"] == "benign" for r in deduped.values()),
    })


if __name__ == "__main__":
    main()
