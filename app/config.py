from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application configuration from environment variables"""
    
    # Application
    APP_NAME: str = "Medical RAG Chatbot"
    DEBUG: bool = False
    
    # Database
    DATABASE_URL: str
    
    # Qdrant Vector DB
    QDRANT_URL: str
    QDRANT_API_KEY: Optional[str] = None
    QDRANT_COLLECTION: str = "medical_knowledge_base"
    
    # Embedding
    EMBEDDING_MODEL: str = "BAAI/bge-base-en-v1.5"
    
    # LLM Backend
    RAG_BACKEND: str = "openai"  # openai, groq, gemini, ollama
    
    # API Keys
    OPENAI_API_KEY: Optional[str] = None
    GROQ_API_KEY: Optional[str] = None
    GEMINI_API_KEY: Optional[str] = None
    HF_API_KEY: Optional[str] = None
    GOOGLE_MAPS_API_KEY: Optional[str] = None
    
    # Authentication
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # CORS
    FRONTEND_URL: str = "http://localhost:5173"
    
    # Server
    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000
    
    # RAG Settings
    TOP_K_RESULTS: int = 5
    CHUNK_SIZE: int = 1000
    OVERLAP: int = 150
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()