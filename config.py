# @specs/architecture.md
"""
Application configuration settings.
Loads environment variables and provides configuration objects.
"""

import os
from typing import List
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Database - Fixed for Neon
    DATABASE_URL: str = "postgresql://neondb_owner:npg_G2WdLy8hvxzm@ep-flat-scene-akkxdc6y-pooler.c-3.us-west-2.aws.neon.tech/todo?sslmode=require"
    
    # JWT Authentication
    JWT_SECRET_KEY: str = "your-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours
    
    # OpenAI
    OPENAI_API_KEY: str = ""
    
    # Application
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    
    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    
    # Security
    BCRYPT_ROUNDS: int = 12
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Create settings instance
settings = Settings()