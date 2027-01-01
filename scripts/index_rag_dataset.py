"""Embed a prepared JSONL corpus into the local ChromaDB collection."""
import argparse
from pathlib import Path

from app.core.config import get_settings
from app.rag.embeddings import get_embedder
from app.rag.ingestion import ingest_records, read_jsonl
from app.rag.vector_store import ChromaVectorStore


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/rag/combined.jsonl")
    args = parser.parse_args()
    settings = get_settings()
    embedder = get_embedder(settings.rag_embedding_model)
    store = ChromaVectorStore(
        settings.rag_persist_directory, settings.rag_collection_name, embedder
    )
    records = read_jsonl(Path(args.input))
    count = ingest_records(store, records)
    print(f"Indexed/upserted {count} records. Chroma collection now contains {store.count} records.")


if __name__ == "__main__":
    main()
