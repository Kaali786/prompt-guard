# PromptGuard deployment checklist

## Pages retained
- `/demo`: public scanner and chat demo.
- `/developer`: user registration, login, and personal API-key management.
- `/admin`: separate administrator dashboard. Its data endpoint is protected by a signed admin session.

## Required private environment variables
- `SECRET_KEY`: long, unique random value.
- `ADMIN_USERNAME`: private administrator username.
- `ADMIN_PASSWORD`: unique strong administrator password.
- `LLM_PROVIDER=mock`: use this on hosts without a separately hosted Ollama service.
- `ML_ENABLED=true`: enables the bundled Logistic Regression model.
- `RAG_ENABLED=true`: enables the bundled ChromaDB index.

The `.env.example` file contains the variable names. Do not upload real secrets or a real `.env` file to GitHub.

## Storage warning
The included database default is SQLite. Many free hosts use ephemeral storage, so account records and API keys can be lost on restart/redeploy. Set `DATABASE_URL` to a persistent managed database before allowing real users to rely on accounts or keys.

## Resource warning
The backend loads ChromaDB and sentence-transformers for RAG. The deployment image and memory requirements are much larger than a lightweight FastAPI app. A host with a 512 MB memory limit is unlikely to run the complete Rules + RAG + ML stack reliably. Test startup, `/health`, `/api/v1/rag/status`, and `/api/v1/analyze` on the selected host before announcing it publicly.

## Local verification
Run `pytest -q` from the project root. The current package's test suite passes in the review environment (87 tests). The review environment reports scikit-learn pickle-version warnings because its installed version differs from the model's training version; install the pinned `scikit-learn==1.9.1` from the requirements file for deployment consistency.
