from pydantic_settings import BaseSettings
from pydantic import ConfigDict

class Settings(BaseSettings):
    # TODO(추후 수정 필요): 실 운영 환경에서의 API 키 주입 방식 분리 필요
    OPENAI_API_KEY: str
    OPENAI_BASE_URL: str
    OPENAI_CHAT_MODEL: str
    OPENAI_EMBEDDING_MODEL: str
    
    # Redis
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str
    
    # MongoDB
    MONGO_URL: str = "mongodb://localhost:27017"
    
    # Spring Server
    SPRING_SERVER_URL: str = "http://localhost:8080"

    # FAISS
    FAISS_INDEX_PATH: str = "./data/faiss_index/index.faiss"
    FAISS_DOCS_PATH: str = "./data/faiss_index/docs.pkl"

    model_config = ConfigDict(
        extra="allow"
    )

settings = Settings()
