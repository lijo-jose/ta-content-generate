"""
Configuration settings for the Content Generator service.
"""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Service Info
    SERVICE_NAME: str = "content-generator"
    SERVICE_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    
    # Database
    DATABASE_URL: str
    
    # External Services
    SYLLABUS_API_URL: str
    SYLLABUS_API_TIMEOUT: int = 10
    
    # Qdrant
    QDRANT_URL: str = "http://localhost:6333"
    QDRANT_COLLECTION: str = "content_items"
    
    # OpenAI
    OPENAI_API_KEY: str
    OPENAI_MODEL_SHORT_NOTES: str = "gpt-4o-mini"
    OPENAI_MODEL_DETAILED: str = "gpt-4o"
    OPENAI_MODEL_QUICK_REF: str = "gpt-4o-mini"
    OPENAI_MODEL_QA: str = "gpt-4o-mini"
    OPENAI_MODEL_PROBLEM: str = "gpt-4o"
    OPENAI_MODEL_FLASHCARD: str = "gpt-4o-mini"
    OPENAI_DEFAULT_MODEL: str = "gpt-4o-mini"
    OPENAI_TIMEOUT: int = 60
    OPENAI_MAX_RETRIES: int = 3
    
    # Performance
    MAX_CONCURRENT_GENERATIONS: int = 5
    GENERATION_TIMEOUT: int = 60
    
    # Features
    ENABLE_METRICS: bool = True
    ENABLE_COST_TRACKING: bool = True
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    
    # Security (for future use)
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()


def get_model_for_content_type(content_type: str) -> str:
    """
    Get the appropriate OpenAI model for a content type.
    
    Args:
        content_type: Type of content being generated
        
    Returns:
        Model name to use
    """
    model_map = {
        "short_notes": settings.OPENAI_MODEL_SHORT_NOTES,
        "detailed_description": settings.OPENAI_MODEL_DETAILED,
        "quick_reference": settings.OPENAI_MODEL_QUICK_REF,
        "qa_pair": settings.OPENAI_MODEL_QA,
        "problem": settings.OPENAI_MODEL_PROBLEM,
        "problem_solving": settings.OPENAI_MODEL_PROBLEM,
        "flashcard": settings.OPENAI_MODEL_FLASHCARD,
    }
    
    return model_map.get(content_type, settings.OPENAI_DEFAULT_MODEL)
