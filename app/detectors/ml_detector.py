"""Local TF-IDF + Logistic Regression prompt classifier.

The artifact is loaded once per process. Inference never trains or downloads a model.
"""
from pathlib import Path
from threading import Lock

from app.detectors.base import Detector, DetectorResult, Evidence


class MLDetector(Detector):
    name = "ml"
    version = "1"

    def __init__(self, model_path: str | Path, confidence_threshold: float = 0.70):
        self.confidence_threshold = confidence_threshold
        self.model_path = Path(model_path)
        self._model = None
        self._load_error: str | None = None
        self._lock = Lock()

    def _load(self):
        if self._model is not None:
            return self._model
        if self._load_error:
            raise RuntimeError(self._load_error)
        with self._lock:
            if self._model is not None:
                return self._model
            if self._load_error:
                raise RuntimeError(self._load_error)
            try:
                import joblib
                if not self.model_path.is_absolute():
                    # Resolve relative paths against the repository root, not the shell CWD.
                    root = Path(__file__).resolve().parents[2]
                    path = (root / self.model_path).resolve()
                else:
                    path = self.model_path
                if not path.is_file():
                    raise FileNotFoundError(f"ML model file not found: {path}")
                self._model = joblib.load(path)
                if not callable(getattr(self._model, "predict_proba", None)):
                    raise TypeError("ML artifact does not implement predict_proba")
                return self._model
            except Exception as exc:
                self._load_error = f"{type(exc).__name__}: {exc}"
                raise RuntimeError(self._load_error) from exc

    def analyze(self, ctx) -> DetectorResult:
        text = ctx.normalized.normalized if getattr(ctx, "normalized", None) else ctx.original
        if not isinstance(text, str) or not text.strip():
            return DetectorResult(self.name, 0.0, [], [], [])
        model = self._load()
        probabilities = model.predict_proba([text])[0]
        classes = list(model.classes_)
        malicious_index = next((i for i, label in enumerate(classes)
                                if str(label).strip().lower() in {"1", "true", "malicious"}), None)
        if malicious_index is None:
            raise RuntimeError("ML model has no recognized malicious class label")
        malicious_probability = float(probabilities[malicious_index])
        prediction = "malicious" if malicious_probability >= self.confidence_threshold else "benign"
        evidence = []
        categories = []
        if prediction == "malicious":
            evidence.append(Evidence("ml", "ML-001", "ML_CLASSIFIER", malicious_probability * 100,
                                     "prompt", f"Classifier predicted malicious ({malicious_probability:.4f})"))
            categories.append("ML_CLASSIFIER")
        # Keep score in 0-100 probability units; confidence is exposed by the API metadata.
        return DetectorResult(self.name, malicious_probability * 100, categories, evidence)
