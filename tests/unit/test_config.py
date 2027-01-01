import pytest
from pydantic import ValidationError
from app.core.config import Settings

def test_missing_secret_fails(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)

def test_loads_secret(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "abc")
    assert Settings(_env_file=None).secret_key == "abc"