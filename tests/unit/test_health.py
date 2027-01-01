from fastapi.testclient import TestClient
from app.main import app

def test_health():
    r = TestClient(app).get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

def test_rag_status_is_disabled_by_default(monkeypatch):
    monkeypatch.setenv("RAG_ENABLED", "false")
    from fastapi.testclient import TestClient
    from app.main import app
    response = TestClient(app).get("/api/v1/rag/status")
    assert response.status_code == 200
    assert response.json()["status"] == "disabled"
