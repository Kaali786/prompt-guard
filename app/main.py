from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pathlib import Path
from fastapi.responses import HTMLResponse

from app.api.analyze import router as analyze_router
from app.api.chat import router as chat_router
from app.api.accounts import router as accounts_router
from app.api.admin import router as admin_router

MAX_BODY_BYTES = 1_000_000          # reject anything bigger than ~1 MB early

DEMO_PAGE = Path(__file__).parent / "static" / "demo.html"
DEVELOPER_PAGE = Path(__file__).parent / "static" / "developer.html"
ADMIN_PAGE = Path(__file__).parent / "static" / "admin.html"
DEMO_CSP = ("default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
            "connect-src 'self'; frame-ancestors 'none'")

app = FastAPI(title="PromptGuard", version="0.1.0")
app.include_router(analyze_router)
app.include_router(chat_router)
app.include_router(accounts_router)
app.include_router(admin_router)

@app.on_event('startup')
def initialize_account_tables():
    from app.db.session import Base, get_engine
    from app.api.accounts import Account, ApiKey, UsageEvent
    Base.metadata.create_all(get_engine())


@app.middleware("http")
async def limit_body_size(request: Request, call_next):
    length = request.headers.get("content-length")
    if length and length.isdigit() and int(length) > MAX_BODY_BYTES:
        return JSONResponse({"error": "request_too_large"}, status_code=413)
    return await call_next(request)


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    # Generic message: never echo the attacker's input back or reveal internals
    return JSONResponse({"error": "invalid_request"}, status_code=422)


@app.exception_handler(Exception)
async def unhandled_handler(request: Request, exc: Exception):
    return JSONResponse({"error": "internal_error"}, status_code=500)

@app.get("/demo", response_class=HTMLResponse)
def demo():
    return HTMLResponse(DEMO_PAGE.read_text(encoding="utf-8"), headers={"Content-Security-Policy": DEMO_CSP})

@app.get("/developer", response_class=HTMLResponse)
def developer():
    return HTMLResponse(DEVELOPER_PAGE.read_text(encoding="utf-8"), headers={"Content-Security-Policy": DEMO_CSP})

@app.get("/admin", response_class=HTMLResponse)
def admin():
    return HTMLResponse(ADMIN_PAGE.read_text(encoding="utf-8"), headers={"Content-Security-Policy": DEMO_CSP})

@app.get("/health")
def health():
    return {"status": "ok", "version": app.version}

@app.get("/api/v1/rag/status")
def rag_status():
    """Report whether semantic retrieval is enabled and its local index size."""
    from app.core.config import get_settings
    settings = get_settings()
    if not settings.rag_enabled:
        return {"enabled": False, "status": "disabled", "indexed_records": 0}
    try:
        from app.rag.embeddings import get_embedder
        from app.rag.vector_store import ChromaVectorStore
        store = ChromaVectorStore(
            settings.rag_persist_directory,
            settings.rag_collection_name,
            get_embedder(settings.rag_embedding_model),
        )
        count = store.count
        return {
            "enabled": True,
            "status": "ready" if count else "empty_index",
            "indexed_records": count,
            "embedding_model": settings.rag_embedding_model,
        }
    except Exception:
        return {"enabled": True, "status": "unavailable", "indexed_records": 0}
