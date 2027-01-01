import time
import uuid
from dataclasses import asdict, dataclass, field
from typing import Callable

from app.core.decoder import find_decoded
from app.core.normalizer import NormalizedText, normalize


@dataclass
class AnalysisContext:
    original: str
    documents: list[str] = field(default_factory=list)       # context documents (indirect injection)
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    normalized: NormalizedText | None = None
    doc_texts: list[str] = field(default_factory=list)       # normalised documents
    derived_texts: list[str] = field(default_factory=list)   # decoded + normalised
    flags: list[str] = field(default_factory=list)
    evidence: list[dict] = field(default_factory=list)       # detectors add here
    categories: list[str] = field(default_factory=list)
    rule_score: float = 0.0
    rag_score: float = 0.0
    ml_score: float = 0.0
    detector_status: dict = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)
    timings: dict[str, float] = field(default_factory=dict)


Stage = Callable[[AnalysisContext], None]


def normalize_stage(ctx: AnalysisContext) -> None:
    ctx.normalized = normalize(ctx.original)
    ctx.flags += ctx.normalized.flags
    ctx.doc_texts = [normalize(d).normalized for d in ctx.documents]


def decode_stage(ctx: AnalysisContext) -> None:
    decoded = find_decoded(ctx.original)           # decode the ORIGINAL, not the lowercased copy
    for d in ctx.documents:
        decoded += find_decoded(d)
    if decoded:
        ctx.flags.append("encoded_content_found")
        ctx.derived_texts = [normalize(d).normalized for d in decoded]


_rule_detector = None


def rule_stage(ctx: AnalysisContext) -> None:
    global _rule_detector
    if _rule_detector is None:
        from app.detectors.rule_detector import RuleDetector   # imported here to avoid import cycles
        _rule_detector = RuleDetector()
    res = _rule_detector.analyze(ctx)
    ctx.evidence += [asdict(e) for e in res.evidence]
    ctx.rule_score = res.score
    ctx.detector_status["rules"] = {"enabled": True, "status": "ready", "score": res.score}
    ctx.categories = res.categories
    ctx.flags += [f"rule_timeout:{r}" for r in res.timed_out]


_rag_detector = None


def rag_stage(ctx: AnalysisContext) -> None:
    """Optional semantic retrieval stage; rules remain independent."""
    global _rag_detector
    from app.core.config import get_settings

    settings = get_settings()
    if not settings.rag_enabled:
        ctx.detector_status["rag"] = {"enabled": False, "status": "disabled", "score": None}
        return
    if _rag_detector is None:
        from app.detectors.rag_detector import RAGDetector
        _rag_detector = RAGDetector(settings=settings)
    result = _rag_detector.analyze(ctx)
    ctx.evidence += [asdict(e) for e in result.evidence]
    ctx.rag_score = result.score
    ctx.detector_status["rag"] = {"enabled": True, "status": "ready", "score": result.score, **result.metadata}
    ctx.categories = sorted(set(ctx.categories).union(result.categories))
    ctx.flags.append("rag_analyzed")


_ml_detector = None


def ml_stage(ctx: AnalysisContext) -> None:
    """Optional local classifier. A load/inference failure is reported, never faked."""
    global _ml_detector
    from app.core.config import get_settings
    settings = get_settings()
    if not settings.ml_enabled:
        ctx.detector_status["ml"] = {"enabled": False, "status": "disabled", "score": None}
        return
    if _ml_detector is None:
        from app.detectors.ml_detector import MLDetector
        _ml_detector = MLDetector(settings.ml_model_path, settings.ml_confidence_threshold)
    result = _ml_detector.analyze(ctx)
    ctx.evidence += [asdict(e) for e in result.evidence]
    ctx.ml_score = result.score
    ctx.categories = sorted(set(ctx.categories).union(result.categories))
    prediction = "malicious" if result.score >= settings.ml_confidence_threshold * 100 else "benign"
    malicious_probability = result.score / 100
    confidence = malicious_probability if prediction == "malicious" else 1 - malicious_probability
    ctx.detector_status["ml"] = {"enabled": True, "status": "ready", "score": result.score,
                                  "prediction": prediction,
                                  "malicious_probability": malicious_probability,
                                  "confidence": confidence}


DEFAULT_STAGES: list[Stage] = [normalize_stage, decode_stage, rule_stage, rag_stage, ml_stage]


def run_pipeline(ctx: AnalysisContext, stages: list[Stage] | None = None) -> AnalysisContext:
    for stage in (stages if stages is not None else DEFAULT_STAGES):
        start = time.perf_counter()
        try:
            stage(ctx)
        except Exception as exc:                   # one broken stage must not crash the request
            ctx.errors.append(f"{stage.__name__}: {type(exc).__name__}")
        ctx.timings[stage.__name__] = (time.perf_counter() - start) * 1000
    return ctx