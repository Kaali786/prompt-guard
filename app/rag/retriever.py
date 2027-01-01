from app.rag.schemas import RAGMatch


def retrieve_matches(store, text: str, top_k: int = 5) -> list[RAGMatch]:
    matches = []
    for row in store.query(text, top_k=top_k):
        matches.append(RAGMatch(
            id=str(row["id"]),
            text=str(row.get("text", "")),
            label=str(row.get("label", "unknown")).casefold(),
            category=str(row.get("category", "UNKNOWN")),
            source=str(row.get("source", "unknown")),
            similarity=float(row.get("similarity", 0.0)),
        ))
    return matches
