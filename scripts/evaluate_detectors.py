"""Evaluate detector combinations on the untouched processed test split.

Thresholds must be selected using validation data before running this script.
RAG evaluation requires its local Chroma index and embedding model to be available.
"""
import argparse
import json
import os
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["rules", "rag", "ml", "rules-rag", "rules-ml", "all"], default="all")
    parser.add_argument("--output", default="reports/detector_evaluation.json")
    args = parser.parse_args()
    modes = {
        "rules": {"rules"}, "rag": {"rag"}, "ml": {"ml"},
        "rules-rag": {"rules", "rag"}, "rules-ml": {"rules", "ml"},
        "all": {"rules", "rag", "ml"},
    }
    enabled = modes[args.mode]
    os.environ.setdefault("SECRET_KEY", "evaluation-only-not-a-secret")
    os.environ["RAG_ENABLED"] = str("rag" in enabled).lower()
    os.environ["ML_ENABLED"] = str("ml" in enabled).lower()

    from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score,
                                 confusion_matrix)
    from app.core.pipeline import (AnalysisContext, normalize_stage, decode_stage,
                                    rule_stage, rag_stage, ml_stage, run_pipeline)
    from app.core.config import get_settings
    from app.core.scoring import combined_risk
    settings = get_settings()

    data = [json.loads(line) for line in (ROOT / "data/ml/processed/test.jsonl").open(encoding="utf-8") if line.strip()]
    stages = [normalize_stage, decode_stage]
    if "rules" in enabled: stages.append(rule_stage)
    if "rag" in enabled: stages.append(rag_stage)
    if "ml" in enabled: stages.append(ml_stage)

    y_true, y_pred, latencies = [], [], []
    for row in data:
        ctx = AnalysisContext(original=row["text"])
        start = time.perf_counter()
        run_pipeline(ctx, stages)
        latencies.append((time.perf_counter() - start) * 1000)
        if ctx.errors:
            raise RuntimeError(f"Detector pipeline failed: {ctx.errors}; check local model/index setup")
        # Use the classifier's fixed 0.70 threshold; rule/RAG decisions retain the
        # project's provisional 30/70 policy thresholds. Do not tune on this split.
        risk, _ = combined_risk(ctx, settings)
        y_true.append(int(row["label"]))
        y_pred.append(int(risk >= 50.0))

    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    result = {
        "mode": args.mode, "samples": len(y_true),
        "accuracy": accuracy_score(y_true, y_pred),
        "precision": precision_score(y_true, y_pred, zero_division=0),
        "recall": recall_score(y_true, y_pred, zero_division=0),
        "f1": f1_score(y_true, y_pred, zero_division=0),
        "confusion_matrix": [[int(tn), int(fp)], [int(fn), int(tp)]],
        "false_positive_rate": fp / (fp + tn) if fp + tn else 0.0,
        "false_negative_rate": fn / (fn + tp) if fn + tp else 0.0,
        "mean_latency_ms": sum(latencies) / len(latencies),
        "p95_latency_ms": sorted(latencies)[min(len(latencies)-1, int(.95 * len(latencies)))],
        "note": "This script reports fixed-threshold test metrics; tune thresholds on validation data only. RAG requires its local index.",
    }
    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
