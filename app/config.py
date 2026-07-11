from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Gmina RAG Case Study"
    environment: str = "development"
    host: str = "0.0.0.0"
    port: int = 8080
    data_dir: Path = Path("data")
    database_path: Path = Path("data/logs/rag_runs.sqlite3")
    qdrant_url: str = "http://127.0.0.1:6333"
    qdrant_collection: str = "gmina_documents"
    embedding_model: str = "intfloat/multilingual-e5-base"
    llm_base_url: str = "http://127.0.0.1:8000/v1"
    llm_api_key: str = "local"
    llm_model: str = "local-model"
    retrieval_top_k: int = Field(default=8, ge=1, le=50)
    max_context_chunks: int = Field(default=6, ge=1, le=20)
    min_retrieval_score: float = Field(default=0.62, ge=0, le=1)
    chunk_size: int = Field(default=900, ge=200)
    chunk_overlap: int = Field(default=150, ge=0)
    max_answer_tokens: int = Field(default=800, ge=64)
    llm_connect_timeout_seconds: float = Field(default=5, gt=0)
    llm_request_timeout_seconds: float = Field(default=120, gt=0)

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
