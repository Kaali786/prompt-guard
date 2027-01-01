# PromptGuard RAG detector setup

PromptGuard's RAG detector retrieves semantically similar, labeled prompt-injection examples from a local ChromaDB collection. Retrieved text is **evidence only**; it is never inserted into the LLM prompt as an instruction.

## Data sources and licensing

The dataset builder combines:

- `3nesdeniz/agentic-prompt-injection-5k` (CC BY 4.0; training split only)
- `deepset/prompt-injections` (dataset card reports Apache-2.0; its embedded metadata also describes CC BY 4.0; verify the current upstream license before redistribution)
- `data/rag/synthetic_seed.jsonl` (original synthetic examples included with this project)

The builder intentionally imports only the `train` split. Keep the upstream datasets' attribution and license terms when sharing a derived corpus. It does not fetch BIPIA automatically because Microsoft's original benchmark requires task-specific context and attack files and includes upstream data with separate usage terms.

## Install

```bash
pip install -r requirements.txt
```

## Prepare a combined corpus

With internet access:

```bash
python -m scripts.build_rag_dataset
```

Without internet access (synthetic seed data only):

```bash
python -m scripts.build_rag_dataset --synthetic-only
```

Optional row cap for a quick first build:

```bash
python -m scripts.build_rag_dataset --max-per-source 500
```

## Build the Chroma index

Set `SECRET_KEY` in `.env` first. Then run:

```bash
python -m scripts.index_rag_dataset
```

The first run downloads `sentence-transformers/all-MiniLM-L6-v2` unless it is already cached. The Chroma collection is persisted under `data/vector_db` by default.

## Enable RAG in the API

Add to `.env`:

```dotenv
RAG_ENABLED=true
RAG_PERSIST_DIRECTORY=./data/vector_db
RAG_COLLECTION_NAME=prompt_injection_signatures
RAG_EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
RAG_TOP_K=5
RAG_SIMILARITY_THRESHOLD=0.72
RAG_MIN_CLASS_MARGIN=0.03
```

Restart FastAPI after changing settings. RAG is disabled by default so existing rules-only behavior remains available before the local index has been prepared.

## How the score works

The detector compares the best malicious neighbor against the best benign neighbor. It emits evidence only when the malicious similarity meets `RAG_SIMILARITY_THRESHOLD` and exceeds the best benign similarity by `RAG_MIN_CLASS_MARGIN`. Its 50–80 score is an **experimental ranking heuristic, not a calibrated probability**. Tune the threshold on a validation set and report false positives/false negatives; never tune it on the held-out test set.

## API behavior

`POST /api/v1/analyze` and protected `POST /api/v1/chat` run RAG when enabled. Evidence entries identify `source=rag`, the matched corpus record, similarity, and whether the inspected text came from the prompt, a document, or decoded content. Unprotected chat remains intentionally unprotected for the demonstration.

If RAG is enabled but its analysis fails, protected chat is held rather than silently forwarding content. An empty index returns no RAG matches; it does not prove the input is benign.
