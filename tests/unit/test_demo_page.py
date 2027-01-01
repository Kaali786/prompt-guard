from fastapi.testclient import TestClient
from app.main import app


def test_s8_demo_page_is_served():
    r = TestClient(app).get("/demo")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
    assert "PromptGuard" in r.text
    assert "Content-Security-Policy" in r.headers


def test_demo_page_never_uses_innerhtml_for_model_output():
    html = TestClient(app).get("/demo").text
    # R15: model output must be rendered as text. Check for real uses, not comments.
    for forbidden in (".innerHTML", "insertAdjacentHTML", "document.write", "outerHTML"):
        assert forbidden not in html