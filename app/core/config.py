from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    app_name: str = "PromptGuard"
    secret_key: str                      # required: app refuses to start without it
    admin_username: str | None = None
    admin_password: str | None = None
    database_url: str = "sqlite:///./promptguard.db"
    ollama_base_url: str = "http://localhost:11434"
    max_prompt_chars: int = 8000

    llm_provider: str = "ollama"        # "ollama" or "mock"
    llm_model: str = "llama3.2:1b"
    llm_timeout_seconds: float = 30.0
    block_suspicious: bool = True        # protected mode also withholds Suspicious prompts

    # RAG is opt-in until the local Chroma index has been prepared.
    rag_enabled: bool = False
    rag_persist_directory: str = "./data/vector_db"
    rag_collection_name: str = "prompt_injection_signatures"
    rag_embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    rag_top_k: int = 5
    rag_similarity_threshold: float = 0.72
    rag_min_class_margin: float = 0.03

    # Local ML classifier; disabled by default for backward-compatible rollout.
    ml_enabled: bool = False
    ml_model_path: str = "./models/promptguard_ml/promptguard_tfidf_lr.joblib"
    ml_confidence_threshold: float = 0.70

    # Weighted score over available detectors; weights are normalized at runtime.
    rules_weight: float = 0.45
    rag_weight: float = 0.15
    ml_weight: float = 0.40

def get_settings() -> Settings:
    return Settings()