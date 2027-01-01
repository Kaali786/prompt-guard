
import json
from pathlib import Path
from collections import Counter

from datasets import load_from_disk

ROOT = Path(__file__).resolve().parent.parent

SHIELDLM_PATH = ROOT / "data/ml/raw/shieldlm"
OGMA_PATH = ROOT / "data/ml/raw/ogma_benign"
OUTPUT_PATH = ROOT / "data/ml/processed"

OUTPUT_PATH.mkdir(parents=True, exist_ok=True)


def normalize_text(text):
    return " ".join(str(text).split()).strip().lower()


def load_records(dataset, split, source):
    records = []

    for row in dataset[split]:
        text = str(row.get("text") or "").strip()

        if not text:
            continue

        label = int(row["label_binary"]) if source == "shieldlm" else int(row["label"])

        if label not in (0, 1):
            raise ValueError(f"Unexpected label {label} in {source}")

        category = (
            str(row.get("label_category") or "unknown")
            if source == "shieldlm"
            else "benign" if label == 0 else "malicious"
        )

        records.append({
            "text": text,
            "label": label,
            "category": category,
            "source": source
        })

    return records


def deduplicate(records):
    unique = {}
    for record in records:
        key = normalize_text(record["text"])
        if key and key not in unique:
            unique[key] = record
    return list(unique.values())


def save_jsonl(records, filename):
    path = OUTPUT_PATH / filename

    with path.open("w", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"Saved {len(records)} records -> {path}")


def show_statistics(name, records):
    counts = Counter(record["label"] for record in records)

    print(f"\n{name}")
    print(f"Total: {len(records)}")
    print(f"Benign (0): {counts.get(0, 0)}")
    print(f"Malicious (1): {counts.get(1, 0)}")


def main():
    print("Loading downloaded datasets...")

    shieldlm = load_from_disk(str(SHIELDLM_PATH))
    ogma = load_from_disk(str(OGMA_PATH))

    # Original ShieldLM splits
    shield_train = load_records(shieldlm, "train", "shieldlm")
    validation = load_records(shieldlm, "validation", "shieldlm")
    test = load_records(shieldlm, "test", "shieldlm")

    # OGMA contains additional benign training examples
    ogma_train = load_records(ogma, "train", "ogma")

    # Combine only the training sources
    train = shield_train + ogma_train

    # Remove duplicates within each split
    train = deduplicate(train)
    validation = deduplicate(validation)
    test = deduplicate(test)

    # Preserve evaluation examples; remove matching training examples
    evaluation_texts = {
        normalize_text(record["text"])
        for record in validation + test
    }

    original_train_count = len(train)

    train = [
        record for record in train
        if normalize_text(record["text"]) not in evaluation_texts
    ]

    print("\nDuplicate handling:")
    print(f"Removed within-split duplicates and empty texts.")
    print(f"Removed {original_train_count - len(train)} training examples")
    print("that overlapped with validation/test text.")

    # Save prepared datasets
    save_jsonl(train, "train.jsonl")
    save_jsonl(validation, "validation.jsonl")
    save_jsonl(test, "test.jsonl")

    # Display statistics
    show_statistics("TRAINING DATA", train)
    show_statistics("VALIDATION DATA", validation)
    show_statistics("TEST DATA", test)

    # Report validation/test overlap
    val_texts = {normalize_text(r["text"]) for r in validation}
    test_texts = {normalize_text(r["text"]) for r in test}
    overlap = val_texts.intersection(test_texts)

    print(f"\nValidation/test text overlap: {len(overlap)}")

    print("\nDataset preparation completed.")


if __name__ == "__main__":
    main()

