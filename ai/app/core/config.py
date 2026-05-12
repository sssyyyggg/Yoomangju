from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


AI_DIR = Path(__file__).resolve().parents[2]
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

    # OpenAI API
    OPENAI_API_KEY: str
    OPENAI_BASE_URL: str | None = None
    OPENAI_CHAT_MODEL: str
    OPENAI_TEMPERATURE: float = 0

    OPENAI_EMBEDDING_MODEL: str
    OPENAI_EMBEDDING_DIM: int | None = None
    EMBEDDING_BATCH_SIZE: int = 100
    EMBEDDING_MAX_RETRIES: int = 3
    ADMIN_API_KEY: str | None = None

    # Redis
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str
    
    # MongoDB
    MONGO_URL: str = "mongodb://localhost:27017"
    MONGO_DB_NAME: str = "chatbot_db"
    MONGO_INITDB_DATABASE: str | None = None
    MONGO_SERVER_SELECTION_TIMEOUT_MS: int = 3000
    SPRING_SERVER_URL: str = "http://localhost:8080"

    # Data
    DATA_PATH: str
    TRADITIONAL_DATASET_PATH: str
    TRADITIONAL_INGREDIENT_DICT_PATH: str
    MODERN_DATASET_PATH: str
    MODERN_INGREDIENT_DICT_PATH: str
    SOURCES_DICT_PATH: str
    FAISS_INDEX_PATH: str | None = None
    FAISS_INDEX_PKL_PATH: str | None = None
    FAISS_DOCS_PATH: str | None = None
    FAISS_INDEX_DIR: str | None = None
    BM25_PKL_PATH: str

    MODERN_FAISS_INDEX_PATH: str
    MODERN_FAISS_INDEX_PKL_PATH: str | None = None
    MODERN_BM25_PKL_PATH: str
    AUTO_BUILD_MISSING_INDICES: bool = False

    MAPPING_MAP_PATH: str | None = None

    # Score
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
    def traditional_dataset_path(self) -> Path:
        return resolve_ai_path(self.TRADITIONAL_DATASET_PATH)

    @property
    def sources_dict_path(self) -> Path:
        return resolve_ai_path(self.SOURCES_DICT_PATH)

    @property
    def traditional_ingredient_dict_path(self) -> Path:
        return resolve_ai_path(self.TRADITIONAL_INGREDIENT_DICT_PATH)

    @property
    def modern_dataset_path(self) -> Path:
        return resolve_ai_path(self.MODERN_DATASET_PATH)

    @property
    def modern_ingredient_dict_path(self) -> Path:
        return resolve_ai_path(self.MODERN_INGREDIENT_DICT_PATH)

    @property
    def mongo_db_name(self) -> str:
        return self.MONGO_INITDB_DATABASE or self.MONGO_DB_NAME

    @property
    def faiss_index_path(self) -> Path | None:
        if not self.FAISS_INDEX_PATH:
            return None
        return resolve_ai_path(self.FAISS_INDEX_PATH)

    @property
    def faiss_index_pkl_path(self) -> Path | None:
        if not self.FAISS_INDEX_PKL_PATH:
            return None
        return resolve_ai_path(self.FAISS_INDEX_PKL_PATH)

    @property
    def faiss_docs_path(self) -> Path | None:
        if not self.FAISS_DOCS_PATH:
            return None
        return resolve_ai_path(self.FAISS_DOCS_PATH)

    @property
    def faiss_index_dir(self) -> Path:
        if self.FAISS_INDEX_DIR:
            return resolve_ai_path(self.FAISS_INDEX_DIR)
        if self.faiss_index_path:
            return self.faiss_index_path.parent
        raise ValueError("FAISS_INDEX_DIR 또는 FAISS_INDEX_PATH 설정 필요함")

    @property
    def bm25_pkl_path(self) -> Path:
        return resolve_ai_path(self.BM25_PKL_PATH)

    @property
    def modern_faiss_index_path(self) -> Path:
        return resolve_ai_path(self.MODERN_FAISS_INDEX_PATH)

    @property
    def modern_faiss_index_pkl_path(self) -> Path:
        if self.MODERN_FAISS_INDEX_PKL_PATH:
            return resolve_ai_path(self.MODERN_FAISS_INDEX_PKL_PATH)
        return self.modern_faiss_index_path.with_suffix(".pkl")

    @property
    def modern_faiss_index_dir(self) -> Path:
        return self.modern_faiss_index_path.parent

    @property
    def modern_faiss_index_name(self) -> str:
        index_path = self.modern_faiss_index_path
        pkl_path = self.modern_faiss_index_pkl_path
        if index_path.parent != pkl_path.parent or index_path.stem != pkl_path.stem:
            raise ValueError("MODERN_FAISS_INDEX_PATH and MODERN_FAISS_INDEX_PKL_PATH must share directory and stem")
        return index_path.stem

    @property
    def modern_bm25_pkl_path(self) -> Path:
        return resolve_ai_path(self.MODERN_BM25_PKL_PATH)

    def mapping_map_path(self) -> Path | None:
        if not self.MAPPING_MAP_PATH:
            return None
        return resolve_ai_path(self.MAPPING_MAP_PATH)


settings = Settings()
