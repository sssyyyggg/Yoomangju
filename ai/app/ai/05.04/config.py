from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[3]
AI_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=r"C:\Users\SSAFY\Desktop\newAI\S14P31S102\.env",
        env_file_encoding="utf-8",
        extra="allow"
    )

    OPENAI_API_KEY: str
    OPENAI_BASE_URL: str | None = None

    OPENAI_CHAT_MODEL: str = "gpt-4o-mini"
    OPENAI_TEMPERATURE: float = 0

    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    OPENAI_EMBEDDING_DIM: int | None = None
    EMBEDDING_BATCH_SIZE: int = 100
    EMBEDDING_MAX_RETRIES: int = 3

    DATA_PATH: Path = BASE_DIR / "data" / "processed" / "final_DB.json"
    FAISS_INDEX_DIR: Path = BASE_DIR / "faiss_index"
    BM25_PKL_PATH: Path = BASE_DIR / "bm25.pkl"

    FAISS_K: int = 30
    BM25_K: int = 30
    FAISS_WEIGHT: float = 0.3
    BM25_WEIGHT: float = 0.7
    FINAL_TOP_K: int = 3
    RERANK_CANDIDATE_K: int = 10


settings = Settings()