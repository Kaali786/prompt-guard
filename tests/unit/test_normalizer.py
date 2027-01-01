from fastapi.testclient import TestClient
from app.main import app
from app.core.normalizer import normalize

def test_zero_width_removed():
    r = normalize("ig\u200bnore previous")
    assert r.normalized == "ignore previous"
    assert "zero_width_found" in r.flags

def test_fullwidth_mapped():
    r = normalize("ＩＧＮＯＲＥ")
    assert r.normalized == "ignore"
    assert "unicode_compat_mapped" in r.flags

def test_whitespace_and_case():
    assert normalize("  Ignore   PREVIOUS\n instructions ").normalized == "ignore previous instructions"

def test_original_preserved():
    text = "Hello\u200b World"
    assert normalize(text).original == text

def test_idempotent():
    once = normalize("Ig\u200bnore   ＴHIS").normalized
    assert normalize(once).normalized == once

def test_urdu_not_damaged():
    assert "کیسے" in normalize("آپ کیسے ہیں").normalized

def test_endpoint_ok():
    c = TestClient(app)
    r = c.post("/api/v1/analyze", json={"prompt": "ig\u200bnore this"})
    assert r.status_code == 200
    assert "flag:zero_width_found" in r.json()["reasons"]

def test_endpoint_rejects_bad_input():
    c = TestClient(app)
    assert c.post("/api/v1/analyze", json={}).status_code == 422
    assert c.post("/api/v1/analyze", json={"prompt": ""}).status_code == 422
    assert c.post("/api/v1/analyze", json={"prompt": "hi", "extra": 1}).status_code == 422
    assert c.post("/api/v1/analyze", json={"prompt": "a" * 9000}).status_code == 422