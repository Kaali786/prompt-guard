import time
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.session import get_session
from app.api.accounts import optional_api_key, record_usage
from app.api.schemas import AnalyzeRequest, AnalyzeResponse
from app.core.decision import decide
from app.core.pipeline import AnalysisContext, run_pipeline
from app.core.scoring import combined_risk

router = APIRouter(prefix="/api/v1")


def build_reasons(ctx) -> list[str]:
    reasons = [
        f"{e['source'].upper()} {e['rule_id']} +{int(e['weight'])} [{e['location']}] {e['note']}"
        for e in ctx.evidence
    ]
    reasons += [f"flag:{f}" for f in ctx.flags]
    reasons += [f"stage_error:{e}" for e in ctx.errors]
    return reasons


@router.post("/analyze", response_model=AnalyzeResponse)
def analyze(req: AnalyzeRequest, api_key=Depends(optional_api_key), db: Session = Depends(get_session)):
    start = time.perf_counter()
    ctx = run_pipeline(AnalysisContext(original=req.prompt, documents=req.context_documents))
    reasons = build_reasons(ctx)
    from app.core.config import get_settings
    settings = get_settings()
    risk_score, components = combined_risk(ctx, settings)
    decision = decide(risk_score)
    # An unavailable optional RAG stage must not create a false positive. A failure in
    # core Rules/ML analysis remains fail-closed and requires manual review.
    core_analysis_failed = any(
        error.startswith(("rule_stage:", "ml_stage:")) for error in ctx.errors
    )
    if core_analysis_failed:
        decision = "Suspicious"
        risk_score = max(risk_score, 30.0)
        reasons.append("Core security analysis incomplete; manual review required")
    reasons.append("combined score is a normalized weighted score; detector scores are not directly comparable probabilities")
    record_usage(db, api_key, 'analyze', decision, risk_score)
    return AnalyzeResponse(
        event_id=ctx.event_id, decision=decision, risk_score=risk_score,
        categories=ctx.categories, reasons=reasons,
        latency_ms=int((time.perf_counter() - start) * 1000),
        detectors=ctx.detector_status, combined_components=components)