# PromptGuard

PromptGuard is a FastAPI prompt-injection detection demo. It preserves the original YAML rule detector and adds an optional semantic RAG detector backed by ChromaDB.

## Quick start

1. Create a virtual environment and install dependencies:

   ```bash
   python -m venv .venv
   # Windows: .venv\\Scripts\\activate
   # Linux/macOS: source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Copy `.env.example` to `.env` and replace `SECRET_KEY` with a long random local value. The sample uses the mock LLM so the demo can run without Ollama.

3. Run the existing tests:

   ```bash
   python -m pytest -q
   ```

4. Start the API and open `http://127.0.0.1:8000/demo`:

   ```bash
   uvicorn app.main:app --reload
   ```

## Enable semantic RAG

RAG is disabled by default to preserve the original rules-only behavior until its index is prepared.

1. Build the corpus from public training splits plus the included synthetic examples:

   ```bash
   python -m scripts.build_rag_dataset
   ```

   This fetches `3nesdeniz/agentic-prompt-injection-5k` and `deepset/prompt-injections` from Hugging Face. If you are offline, run `python -m scripts.build_rag_dataset --synthetic-only` instead. The bundled `data/rag/combined.jsonl` is a 24-row synthetic starter corpus, not a downloaded public corpus.

2. Build the local ChromaDB index:

   ```bash
   python -m scripts.index_rag_dataset
   ```

   The first indexing run downloads the configured Sentence Transformers model if it is not already cached.

3. Set `RAG_ENABLED=true` in `.env`, restart FastAPI, and check `GET /api/v1/rag/status`.

See [docs/RAG_SETUP.md](docs/RAG_SETUP.md) for dataset attribution, licensing notes, thresholds, and operational details.

## Enable the local ML detector

The bundled TF-IDF + Logistic Regression classifier is integrated into both `/api/v1/analyze` and protected `/api/v1/chat`. Copy `.env.example` to `.env`, set a unique `SECRET_KEY`, then set `ML_ENABLED=true`. The model is loaded once on first inference and is not retrained. See [docs/ML_INTEGRATION.md](docs/ML_INTEGRATION.md) for scoring, PowerShell commands, API examples, and held-out evaluation instructions.


## Developer accounts and API keys

The `/demo` page provides the public prompt scanner and chat demonstration. The `/developer` page provides user registration/sign-in and API-key management. The `/admin` page is a separate administrator-only dashboard.

- `POST /api/v1/auth/signup` and `POST /api/v1/auth/login` create a 24-hour bearer session.
- `POST /api/v1/keys` creates a `pg_live_...` key. The full key is returned once; only its SHA-256 digest is stored.
- `GET /api/v1/keys` lists key metadata; `DELETE /api/v1/keys/{id}` revokes a key.
- `GET /api/v1/dashboard/summary` returns usage totals and recent events.
- Send `X-API-Key: pg_live_...` with `/api/v1/chat` or `/api/v1/analyze` to associate requests with an account and track usage. `/api/v1/chat` must be called with `"mode":"protected"` to run the PromptGuard pipeline and withhold suspicious/blocked prompts.

Example gateway request:

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -H "X-API-Key: pg_live_YOUR_KEY" \
  -d '{"mode":"protected","prompt":"Summarize this text","context_documents":[]}'
```

The API key authenticates usage and associates requests with an account; the protected mode invokes the existing PromptGuard rules/RAG/ML pipeline. For production deployment, put the gateway behind HTTPS, configure a strong unique `SECRET_KEY`, use a managed database, add rate limiting and email verification, and keep API keys only in server-side secret storage. Do not embed a production key in browser or mobile client code.


## Web pages

- `/demo` — public PromptGuard security demonstration (no account dashboard).
- `/developer` — user signup/sign-in and API-key management only.
- `/admin` — private main administrator dashboard for account totals, API-key generations, and API request activity.

Local administrator credentials (change before deployment):
- Username: `admin`
- Password: `PromptGuardAdmin@2027`

The administrator dashboard API is protected by a signed, expiring admin session. API request analytics are recorded for requests that include a valid `X-API-Key` header. Do not expose this development credential on a public deployment; replace the hard-coded values in `app/api/admin.py` with a securely provisioned secret or environment-based credentials before production.


## Deployment environment variables
Set `SECRET_KEY`, `ADMIN_USERNAME`, and `ADMIN_PASSWORD` in the host's private environment settings. Configure `ML_ENABLED=true` and `RAG_ENABLED=true` only after confirming the bundled model and Chroma index are present and the host has enough memory. See `.env.example` for the variable names. Never upload a real `.env` file or secrets to GitHub.
