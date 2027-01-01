import base64, hashlib, hmac, json
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.db.session import get_session
from app.api.accounts import Account, ApiKey, UsageEvent
from app.core.config import get_settings

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])

class AdminCredentials(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=200)

def _now():
    return datetime.now(timezone.utc)

def _admin_token():
    exp = int((_now() + timedelta(hours=8)).timestamp())
    payload = base64.urlsafe_b64encode(json.dumps({"role":"admin","exp":exp}).encode()).decode().rstrip("=")
    sig = hmac.new(get_settings().secret_key.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return payload + "." + sig

def require_admin(authorization: str | None = Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Administrator sign-in required")
    try:
        payload, sig = authorization[7:].split(".", 1)
        expected = hmac.new(get_settings().secret_key.encode(), payload.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            raise ValueError()
        data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        if data.get("role") != "admin" or int(data.get("exp", 0)) < int(_now().timestamp()):
            raise ValueError()
    except Exception:
        raise HTTPException(401, "Invalid or expired administrator session")
    return True

@router.post("/login")
def admin_login(data: AdminCredentials):
    settings = get_settings()
    # Never ship a usable administrator password in source code.
    if not settings.admin_username or not settings.admin_password:
        raise HTTPException(503, "Administrator credentials are not configured")
    valid_user = hmac.compare_digest(data.username, settings.admin_username)
    valid_pass = hmac.compare_digest(data.password, settings.admin_password)
    if not (valid_user and valid_pass):
        raise HTTPException(401, "Invalid administrator credentials")
    return {"token": _admin_token(), "username": settings.admin_username}

@router.get("/overview")
def admin_overview(_: bool = Depends(require_admin), db: Session = Depends(get_session)):
    total_accounts = db.query(func.count(Account.id)).scalar() or 0
    total_keys = db.query(func.count(ApiKey.id)).scalar() or 0
    active_keys = db.query(func.count(ApiKey.id)).filter(ApiKey.revoked_at.is_(None)).scalar() or 0
    revoked_keys = total_keys - active_keys
    total_requests = db.query(func.count(UsageEvent.id)).scalar() or 0
    blocked = db.query(func.count(UsageEvent.id)).filter(UsageEvent.decision == "Blocked").scalar() or 0
    suspicious = db.query(func.count(UsageEvent.id)).filter(UsageEvent.decision == "Suspicious").scalar() or 0

    key_rows = (db.query(ApiKey, Account.email).join(Account, ApiKey.account_id == Account.id)
                .order_by(ApiKey.created_at.desc()).limit(250).all())
    keys = [{
        "id": k.id, "email": email, "label": k.label, "prefix": k.prefix,
        "created_at": k.created_at.isoformat(),
        "last_used_at": k.last_used_at.isoformat() if k.last_used_at else None,
        "revoked": k.revoked_at is not None, "requests_count": k.requests_count
    } for k, email in key_rows]

    event_rows = (db.query(UsageEvent, Account.email, ApiKey.prefix)
                  .join(Account, UsageEvent.account_id == Account.id)
                  .outerjoin(ApiKey, UsageEvent.api_key_id == ApiKey.id)
                  .order_by(UsageEvent.created_at.desc()).limit(500).all())
    events = [{
        "id": e.id, "email": email, "key_prefix": prefix or "—",
        "endpoint": e.endpoint, "decision": e.decision,
        "risk_score": e.risk_score, "created_at": e.created_at.isoformat()
    } for e, email, prefix in event_rows]
    return {
        "total_accounts": total_accounts, "total_keys": total_keys,
        "active_keys": active_keys, "revoked_keys": revoked_keys,
        "total_requests": total_requests, "blocked": blocked,
        "suspicious": suspicious, "keys": keys, "events": events
    }
