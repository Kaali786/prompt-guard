from types import SimpleNamespace
from app.core.scoring import combined_risk


def test_combined_scoring_renormalizes_available_detectors():
    ctx = SimpleNamespace(rule_score=80, rag_score=20, ml_score=90,
                          detector_status={"rules": {"status": "ready"},
                                           "rag": {"status": "disabled"},
                                           "ml": {"status": "ready"}})
    settings = SimpleNamespace(rules_weight=.45, rag_weight=.15, ml_weight=.40)
    score, parts = combined_risk(ctx, settings)
    assert score == 84.71
    assert set(parts) == {"rules", "ml"}
