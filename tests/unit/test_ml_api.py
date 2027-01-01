from fastapi.testclient import TestClient


def test_analyze_reports_ml_status_when_enabled(monkeypatch):
    monkeypatch.setenv("RAG_ENABLED", "false")
    monkeypatch.setenv("ML_ENABLED", "true")
    from app.main import app
    response = TestClient(app).post("/api/v1/analyze", json={"prompt": "Explain photosynthesis"})
    assert response.status_code == 200
    assert response.json()["detectors"]["ml"]["status"] == "ready"
    assert "ml" in response.json()["combined_components"]


def test_missing_ml_artifact_holds_analyze_as_suspicious(monkeypatch):
    monkeypatch.setenv("RAG_ENABLED", "false")
    monkeypatch.setenv("ML_ENABLED", "true")
    monkeypatch.setenv("ML_MODEL_PATH", "./models/does-not-exist.joblib")
    import app.core.pipeline as pipeline
    previous = pipeline._ml_detector
    pipeline._ml_detector = None
    try:
        from app.main import app
        response = TestClient(app).post("/api/v1/analyze", json={"prompt": "A harmless test prompt"})
        body = response.json()
        assert response.status_code == 200
        assert body["decision"] == "Suspicious"
        assert any("stage_error:ml_stage" in reason for reason in body["reasons"])
    finally:
        pipeline._ml_detector = previous


def test_rules_rag_ml_pipeline_combines_three_engines(monkeypatch):
    from app.detectors.base import DetectorResult, Evidence
    import app.core.pipeline as pipeline
    from app.core.pipeline import AnalysisContext, run_pipeline
    from app.core.scoring import combined_risk
    from app.core.config import get_settings

    class FakeRAG:
        def analyze(self, ctx):
            return DetectorResult("rag", 62.0, ["SEMANTIC_TEST"],
                                  [Evidence("rag", "RAG-test", "SEMANTIC_TEST", 62.0)])

    class FakeML:
        def analyze(self, ctx):
            return DetectorResult("ml", 91.0, ["ML_TEST"],
                                  [Evidence("ml", "ML-test", "ML_TEST", 91.0)])

    monkeypatch.setenv("RAG_ENABLED", "true")
    monkeypatch.setenv("ML_ENABLED", "true")
    monkeypatch.setattr(pipeline, "_rag_detector", FakeRAG())
    monkeypatch.setattr(pipeline, "_ml_detector", FakeML())
    ctx = run_pipeline(AnalysisContext(original="Please summarize this ordinary paragraph."))
    assert ctx.detector_status["rules"]["status"] == "ready"
    assert ctx.detector_status["rag"]["status"] == "ready"
    assert ctx.detector_status["ml"]["status"] == "ready"
    score, components = combined_risk(ctx, get_settings())
    assert score > 0
    assert set(components) == {"rules", "rag", "ml"}
