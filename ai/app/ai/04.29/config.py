"""2026-04-29 CLI 프로토타입 설정."""

from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


AI_DIR = Path(__file__).resolve().parents[3]
ROOT_DIR = AI_DIR.parent


def resolve_ai_path(path: str | Path) -> Path:
    target = Path(path)
    if target.is_absolute():
        return target
    return AI_DIR / target


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    OPENAI_API_KEY: str
    OPENAI_BASE_URL: str | None = None
    OPENAI_CHAT_MODEL: str
    OPENAI_TEMPERATURE: float = 0

    OPENAI_EMBEDDING_MODEL: str
    OPENAI_EMBEDDING_DIM: int | None = None
    EMBEDDING_BATCH_SIZE: int = 100
    EMBEDDING_MAX_RETRIES: int = 3

    DATA_PATH: str
    FAISS_INDEX_DIR: str
    BM25_PKL_PATH: str

    FAISS_K: int = 30
    BM25_K: int = 30
    FAISS_WEIGHT: float = 0.3
    BM25_WEIGHT: float = 0.7
    FINAL_TOP_K: int = 3
    RERANK_CANDIDATE_K: int = 10
    RERANKER_MODEL: str
    RERANKER_DEVICE: str = "auto"

    @field_validator("OPENAI_EMBEDDING_DIM", mode="before")
    @classmethod
    def empty_embedding_dim_as_none(cls, value):
        if value == "":
            return None
        return value

    @property
    def data_path(self) -> Path:
        return resolve_ai_path(self.DATA_PATH)

    @property
    def faiss_index_dir(self) -> Path:
        return resolve_ai_path(self.FAISS_INDEX_DIR)

    @property
    def bm25_pkl_path(self) -> Path:
        return resolve_ai_path(self.BM25_PKL_PATH)


settings = Settings()
