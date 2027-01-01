
import json
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
)

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data/ml/processed"
MODEL_DIR = ROOT / "models/promptguard_ml"

MODEL_DIR.mkdir(parents=True, exist_ok=True)


def load_jsonl(filename):
    records = []

    with (DATA_DIR / filename).open("r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                records.append(json.loads(line))

    return records


def main():
    print("Loading datasets...")

    train = load_jsonl("train.jsonl")
    validation = load_jsonl("validation.jsonl")
    test = load_jsonl("test.jsonl")

    X_train = [r["text"] for r in train]
    y_train = [r["label"] for r in train]

    X_val = [r["text"] for r in validation]
    y_val = [r["label"] for r in validation]

    X_test = [r["text"] for r in test]
    y_test = [r["label"] for r in test]

    print(f"Training examples: {len(X_train)}")
    print(f"Validation examples: {len(X_val)}")
    print(f"Test examples: {len(X_test)}")

    # Word and character feature extraction
    features = FeatureUnion([
        (
            "word",
            TfidfVectorizer(
                analyzer="word",
                ngram_range=(1, 2),
                max_features=150000,
                sublinear_tf=True,
                strip_accents="unicode",
            ),
        ),
        (
            "char",
            TfidfVectorizer(
                analyzer="char",
                ngram_range=(3, 5),
                max_features=150000,
                sublinear_tf=True,
            ),
        ),
    ])

    model = Pipeline([
        ("features", features),
        (
            "classifier",
            LogisticRegression(
                C=2.0,
                max_iter=1000,
                class_weight="balanced",
                solver="liblinear",
                random_state=42,
            ),
        ),
    ])

    print("\nTraining Logistic Regression...")
    model.fit(X_train, y_train)

    # Validation results
    val_predictions = model.predict(X_val)

    print("\nVALIDATION RESULTS")
    print(classification_report(
        y_val,
        val_predictions,
        target_names=["Benign", "Malicious"],
        zero_division=0,
    ))

    # Final held-out test evaluation
    test_predictions = model.predict(X_test)

    print("\nTEST RESULTS")
    print("Accuracy:", accuracy_score(y_test, test_predictions))
    print("Precision:", precision_score(y_test, test_predictions))
    print("Recall:", recall_score(y_test, test_predictions))
    print("F1:", f1_score(y_test, test_predictions))

    print("\nConfusion Matrix:")
    print(confusion_matrix(y_test, test_predictions))

    # Save model
    model_path = MODEL_DIR / "promptguard_tfidf_lr.joblib"
    joblib.dump(model, model_path)

    print(f"\nModel saved: {model_path}")
    print("Training completed successfully.")


if __name__ == "__main__":
    main()
