from app.detectors.base import Detector, DetectorResult, Evidence
from app.detectors.rule_loader import Rule, load_rules

MAX_SCAN_CHARS = 20_000
LOCATION_BONUS = {"prompt": 0, "document": 10, "decoded": 15}   # hidden/encoded hits are riskier


class RuleDetector(Detector):
    name = "rules"
    version = "1"

    def __init__(self, rules: list[Rule] | None = None, timeout: float = 0.05):
        self.rules = rules if rules is not None else load_rules()
        self.timeout = timeout    # seconds per regex: stops catastrophic backtracking (ReDoS)

    def _texts(self, ctx):
        texts = []
        if ctx.normalized is not None:
            texts.append(("prompt", ctx.normalized.normalized))
        texts += [("document", t) for t in getattr(ctx, "doc_texts", [])]
        texts += [("decoded", t) for t in getattr(ctx, "derived_texts", [])]
        return [(loc, t[:MAX_SCAN_CHARS]) for loc, t in texts]

    def analyze(self, ctx) -> DetectorResult:
        best: dict[str, Evidence] = {}
        timed_out: list[str] = []
        used_decoded = False
        for loc, text in self._texts(ctx):
            for rule in self.rules:
                try:
                    hit = rule.pattern.search(text, timeout=self.timeout)
                except TimeoutError:
                    if rule.id not in timed_out:
                        timed_out.append(rule.id)
                    continue
                if not hit:
                    continue
                if loc == "decoded":
                    used_decoded = True
                w = min(100, rule.weight + LOCATION_BONUS[loc])
                if rule.id not in best or w > best[rule.id].weight:
                    best[rule.id] = Evidence("rules", rule.id, rule.category, w, loc, rule.description)
        evidence = sorted(best.values(), key=lambda e: -e.weight)
        if used_decoded:
            evidence.append(Evidence("rules", "EO-100", "ENCODING_OBFUSCATION", 30, "decoded",
                                     "Attack text was hidden inside an encoding"))
        weights = sorted((e.weight for e in evidence), reverse=True)
        score = 0.0
        if weights:
            score = min(100.0, weights[0] + 10 * (len(weights) - 1))
        return DetectorResult(self.name, score, sorted({e.category for e in evidence}),
                              evidence, timed_out)