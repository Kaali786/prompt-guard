from pathlib import Path
from typing import Any


class ChromaVectorStore:
    """Small ChromaDB adapter. Documents are treated as untrusted data."""

    def __init__(self, path: str, collection_name: str, embedder):
        try:
            import chromadb
        except ImportError as exc:
            raise RuntimeError("chromadb is required when RAG_ENABLED=true") from exc

        Path(path).mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=path)
        self._collection = self._client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        self.embedder = embedder

    @property
    def count(self) -> int:
        return self._collection.count()

    def add(self, records: list[dict[str, Any]]) -> int:
        if not records:
            return 0
        ids = [str(r["id"]) for r in records]
        texts = [str(r["text"]) for r in records]
        vectors = self.embedder.encode(texts)
        metadata = [
            {
                "label": str(r["label"]),
                "category": str(r.get("category", "UNKNOWN")),
                "source": str(r.get("source", "unknown")),
                "attack_type": str(r.get("attack_type", "unknown")),
            }
            for r in records
        ]
        self._collection.upsert(
            ids=ids, documents=texts, embeddings=vectors, metadatas=metadata
        )
        return len(records)

    def query(self, text: str, top_k: int = 5) -> list[dict[str, Any]]:
        if self.count == 0:
            return []
        vector = self.embedder.encode([text])[0]
        result = self._collection.query(
            query_embeddings=[vector],
            n_results=min(max(1, top_k), self.count),
            include=["documents", "metadatas", "distances"],
        )
        rows = []
        ids = (result.get("ids") or [[]])[0]
        docs = (result.get("documents") or [[]])[0]
        metas = (result.get("metadatas") or [[]])[0]
        distances = (result.get("distances") or [[]])[0]
        for rid, doc, meta, distance in zip(ids, docs, metas, distances):
            rows.append({
                "id": rid,
                "text": doc or "",
                "label": (meta or {}).get("label", "unknown"),
                "category": (meta or {}).get("category", "UNKNOWN"),
                "source": (meta or {}).get("source", "unknown"),
                "attack_type": (meta or {}).get("attack_type", "unknown"),
                "similarity": max(-1.0, min(1.0, 1.0 - float(distance))),
            })
        return rows
