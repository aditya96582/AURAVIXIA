"""
Application configuration
"""
import os
from typing import List, Optional, Dict, Any, ClassVar
from pydantic_settings import BaseSettings
from pydantic import field_validator

class Settings(BaseSettings):
    # API Settings
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "ALH Medical API"
    VERSION: str = "1.0.0"
    
    # Security
    SECRET_KEY: str = "alh-medical-secret-key-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 5
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    ALGORITHM: str = "HS256"
    
    # Database
    DATABASE_URL: str = "sqlite:///./alh_medical.db"
    
    # CORS
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://localhost:3000"
    ]
    
    # Medical Device Settings
    VITAL_UPDATE_INTERVAL: int = 2  # seconds
    EMERGENCY_THRESHOLDS: ClassVar[Dict[str, int]] = {
        "heart_rate_min": 40,
        "heart_rate_max": 180,
        "spo2_min": 88,
        "systolic_bp_max": 180,
        "diastolic_bp_max": 110,
        "systolic_bp_min": 85,
        "diastolic_bp_min": 50
    }
    
    # Therapy Settings
    MAX_SESSION_DURATION: int = 30  # minutes
    MIN_WALLET_BALANCE: int = 4900  # paise (₹49)
    
    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v):
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)

    model_config = {
        "env_file": ".env",
        "extra": "ignore"
    }

settings = Settings()