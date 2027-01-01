
import base64, hashlib, hmac, json, secrets, uuid
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, Session, relationship
from app.db.session import Base, get_session
from app.core.config import get_settings

router = APIRouter(prefix="/api/v1")

def now():
    return datetime.now(timezone.utc)

class Account(Base):
    __tablename__ = "accounts"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(256))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class ApiKey(Base):
    __tablename__ = "api_keys"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"), index=True)
    label: Mapped[str] = mapped_column(String(80), default="Default key")
    prefix: Mapped[str] = mapped_column(String(24), index=True)
    key_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    requests_count: Mapped[int] = mapped_column(Integer, default=0)

class UsageEvent(Base):
    __tablename__ = "usage_events"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    account_id: Mapped[str] = mapped_column(ForeignKey("accounts.id"), index=True)
    api_key_id: Mapped[str | None] = mapped_column(ForeignKey("api_keys.id"), nullable=True, index=True)
    endpoint: Mapped[str] = mapped_column(String(80), default="chat")
    decision: Mapped[str] = mapped_column(String(16), default="Unknown")
    risk_score: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)

def _pw_hash(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return "scrypt$" + base64.urlsafe_b64encode(salt).decode() + "$" + base64.urlsafe_b64encode(digest).decode()

def _pw_verify(password: str, stored: str) -> bool:
    try:
        _, salt_s, digest_s = stored.split("$")
        salt = base64.urlsafe_b64decode(salt_s)
        expected = base64.urlsafe_b64decode(digest_s)
        actual = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False

def _token(account_id: str) -> str:
    exp = int((now() + timedelta(hours=24)).timestamp())
    payload = base64.urlsafe_b64encode(json.dumps({"sub": account_id, "exp": exp}).encode()).decode().rstrip("=")
    secret = get_settings().secret_key.encode()
    sig = hmac.new(secret, payload.encode(), hashlib.sha256).hexdigest()
    return payload + "." + sig

def _read_token(token: str) -> str:
    try:
        payload, sig = token.split(".", 1)
        expected = hmac.new(get_settings().secret_key.encode(), payload.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected): raise ValueError()
        data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        if int(data["exp"]) < int(now().timestamp()): raise ValueError()
        return data["sub"]
    except Exception:
        raise HTTPException(401, "Invalid or expired session")

class Credentials(BaseModel):
    email: str = Field(min_length=5, max_length=320)
    password: str = Field(min_length=10, max_length=128)

class KeyCreate(BaseModel):
    label: str = Field(default="My integration", min_length=1, max_length=80)

def current_account(authorization: str | None = Header(default=None), db: Session = Depends(get_session)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Sign in required")
    account_id = _read_token(authorization[7:])
    account = db.get(Account, account_id)
    if not account: raise HTTPException(401, "Account not found")
    return account

@router.post("/auth/signup")
def signup(data: Credentials, db: Session = Depends(get_session)):
    email = data.email.strip().lower()
    if "@" not in email or "." not in email.rsplit("@", 1)[-1]:
        raise HTTPException(422, "Enter a valid email address")
    if db.query(Account).filter(func.lower(Account.email) == email).first():
        raise HTTPException(409, "An account with this email already exists")
    account = Account(email=email, password_hash=_pw_hash(data.password))
    db.add(account); db.commit(); db.refresh(account)
    return {"token": _token(account.id), "account": {"id": account.id, "email": account.email}}

@router.post("/auth/login")
def login(data: Credentials, db: Session = Depends(get_session)):
    email = data.email.strip().lower()
    account = db.query(Account).filter(func.lower(Account.email) == email).first()
    if not account or not _pw_verify(data.password, account.password_hash):
        raise HTTPException(401, "Email or password is incorrect")
    return {"token": _token(account.id), "account": {"id": account.id, "email": account.email}}

@router.get("/auth/me")
def me(account: Account = Depends(current_account)):
    return {"id": account.id, "email": account.email, "created_at": account.created_at.isoformat()}

@router.post("/keys")
def create_key(data: KeyCreate, account: Account = Depends(current_account), db: Session = Depends(get_session)):
    raw = "pg_live_" + secrets.token_urlsafe(32)
    row = ApiKey(account_id=account.id, label=data.label.strip(), prefix=raw[:16],
                 key_hash=hashlib.sha256(raw.encode()).hexdigest())
    db.add(row); db.commit(); db.refresh(row)
    # The raw key is returned exactly once; it is never stored.
    return {"id": row.id, "label": row.label, "key": raw, "prefix": row.prefix,
            "created_at": row.created_at.isoformat()}

@router.get("/keys")
def list_keys(account: Account = Depends(current_account), db: Session = Depends(get_session)):
    rows = db.query(ApiKey).filter(ApiKey.account_id == account.id).order_by(ApiKey.created_at.desc()).all()
    return [{"id": x.id, "label": x.label, "prefix": x.prefix, "created_at": x.created_at.isoformat(),
             "last_used_at": x.last_used_at.isoformat() if x.last_used_at else None,
             "revoked": x.revoked_at is not None, "requests_count": x.requests_count} for x in rows]

@router.delete("/keys/{key_id}")
def revoke_key(key_id: str, account: Account = Depends(current_account), db: Session = Depends(get_session)):
    row = db.query(ApiKey).filter(ApiKey.id == key_id, ApiKey.account_id == account.id).first()
    if not row: raise HTTPException(404, "API key not found")
    if not row.revoked_at:
        row.revoked_at = now(); db.commit()
    return {"status": "revoked"}

def authenticate_api_key(raw: str, db: Session):
    digest = hashlib.sha256(raw.encode()).hexdigest()
    row = db.query(ApiKey).filter(ApiKey.key_hash == digest).first()
    if not row or row.revoked_at: raise HTTPException(401, "Invalid or revoked API key")
    row.last_used_at = now()
    row.requests_count += 1
    db.commit()
    return row

@router.get("/dashboard/summary")
def dashboard(account: Account = Depends(current_account), db: Session = Depends(get_session)):
    events = db.query(UsageEvent).filter(UsageEvent.account_id == account.id).order_by(UsageEvent.created_at.desc()).limit(100).all()
    keys = db.query(ApiKey).filter(ApiKey.account_id == account.id).all()
    total = db.query(func.count(UsageEvent.id)).filter(UsageEvent.account_id == account.id).scalar() or 0
    blocked = sum(1 for e in events if e.decision == "Blocked")
    suspicious = sum(1 for e in events if e.decision == "Suspicious")
    return {"total_requests": total, "blocked": blocked, "suspicious": suspicious,
            "active_keys": sum(1 for k in keys if not k.revoked_at),
            "events": [{"id": e.id, "created_at": e.created_at.isoformat(), "endpoint": e.endpoint,
                        "decision": e.decision, "risk_score": e.risk_score} for e in events]}

def optional_api_key(x_api_key: str | None = Header(default=None), db: Session = Depends(get_session)):
    if not x_api_key: return None
    return authenticate_api_key(x_api_key, db)

def record_usage(db: Session, key: ApiKey | None, endpoint: str, decision: str | None, score: float):
    if key:
        db.add(UsageEvent(account_id=key.account_id, api_key_id=key.id, endpoint=endpoint,
                          decision=decision or "Unknown", risk_score=max(0, min(100, int(score)))))
        db.commit()
