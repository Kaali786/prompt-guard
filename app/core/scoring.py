"""Combine heterogeneous detector risk scores without treating them as probabilities."""

def combined_risk(ctx, settings) -> tuple[float, dict]:
    candidates = {
        "rules": (ctx.rule_score, settings.rules_weight),
        "rag": (ctx.rag_score, settings.rag_weight),
        "ml": (ctx.ml_score, settings.ml_weight),
    }
    available = {name: (float(score), float(weight)) for name, (score, weight) in candidates.items()
                 if ctx.detector_status.get(name, {}).get("status") == "ready" and weight > 0}
    if not available:
        return 0.0, {}
    total_weight = sum(weight for _, weight in available.values())
    # Normalize weights across detectors that actually ran. RAG is explicitly heuristic;
    # ML is a model probability scaled to 0-100; rules are severity-weighted points.
    score = sum(value * weight for value, weight in available.values()) / total_weight
    return round(max(0.0, min(100.0, score)), 2), {
        name: {"score": round(value, 2), "configured_weight": weight}
        for name, (value, weight) in available.items()
    }
