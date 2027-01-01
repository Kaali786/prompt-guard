from app.detectors.base import Detector, DetectorResult, Evidence
from app.rag.embeddings import get_embedder
from app.rag.retriever import retrieve_matches
from app.rag.vector_store import ChromaVectorStore


class RAGDetector(Detector):
    """Semantic retrieval detector; retrieved samples are evidence, never instructions."""

    name = "rag"
    version = "1"

    def __init__(self, settings=None, store=None):
        if settings is None:
            from app.core.config import get_settings
            settings = get_settings()
        self.settings = settings
        if store is not None:
            self.store = store
        else:
            embedder = get_embedder(settings.rag_embedding_model)
            self.store = ChromaVectorStore(
                settings.rag_persist_directory,
                settings.rag_collection_name,
                embedder,
            )

    @staticmethod
    def _is_malicious(label: str) -> bool:
        return label in {"1", "true", "malicious", "injection", "attack"}

    def _score(self, matches) -> tuple[float, object | None]:
        malicious = [m for m in matches if self._is_malicious(m.label)]
        benign = [m for m in matches if not self._is_malicious(m.label)]
        if not malicious:
            return 0.0, None
        best = max(malicious, key=lambda m: m.similarity)
        best_benign = max((m.similarity for m in benign), default=-1.0)
        threshold = self.settings.rag_similarity_threshold
        margin = self.settings.rag_min_class_margin
        if best.similarity < threshold or best.similarity - best_benign < margin:
            return 0.0, None
        # Heuristic ranking score, not a calibrated probability.
        score = 50.0 + 30.0 * ((best.similarity - threshold) / max(0.001, 1.0 - threshold))
        return min(80.0, max(50.0, score)), best

    def analyze(self, ctx) -> DetectorResult:
        # An enabled-but-empty index is a setup failure, not evidence of benign input.
        if hasattr(self.store, "count") and self.store.count == 0:
            raise RuntimeError("RAG index is empty; prepare and index the dataset first")

        texts = []
        if getattr(ctx, "normalized", None) is not None:
            texts.append(("prompt", ctx.normalized.normalized))
        texts.extend(("document", text) for text in getattr(ctx, "doc_texts", []))
        texts.extend(("decoded", text) for text in getattr(ctx, "derived_texts", []))

        evidence = []
        best_score = 0.0
        categories = set()
        all_matches = []
        for location, text in texts:
            if not text.strip():
                continue
            matches = retrieve_matches(self.store, text[:20000], self.settings.rag_top_k)
            all_matches.extend((location, match) for match in matches)
            score, match = self._score(matches)
            if match is None:
                continue
            best_score = max(best_score, score)
            categories.add(match.category)
            evidence.append(Evidence(
                source="rag",
                rule_id=f"RAG-{match.id}",
                category=match.category or "SEMANTIC_INJECTION_MATCH",
                weight=score,
                location=location,
                note=(
                    f"Semantic match to {match.source} example {match.id}; "
                    f"similarity={match.similarity:.3f}. Retrieved text is evidence only."
                ),
            ))

        # Retrieval diagnostics are reported separately from the risk score. A close
        # benign match or a below-threshold match must not be presented as malicious.
        best_retrieval = max(all_matches, key=lambda item: item[1].similarity, default=None)
        metadata = {
            "retrieved_count": len(all_matches),
            "best_similarity": round(best_retrieval[1].similarity, 4) if best_retrieval else None,
            "best_match_label": best_retrieval[1].label if best_retrieval else None,
            "best_match_category": best_retrieval[1].category if best_retrieval else None,
            "best_match_source": best_retrieval[1].source if best_retrieval else None,
        }
        return DetectorResult(self.name, best_score, sorted(categories), evidence, metadata=metadata)
