from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Redis
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    
    # MongoDB
    MONGO_URL: str
    
    # Spring Server
    SPRING_SERVER_URL: str = "http://localhost:8080"

    # Gemini
    GEMINI_API_KEY: str

    # FAISS
    FAISS_INDEX_PATH: str = "./data/faiss_index/index.faiss"
    FAISS_DOCS_PATH: str = "./data/faiss_index/docs.pkl"

    class Config:
        env_file = ".env"

settings = Settings()
