"""
Simple configuration for testing
"""

class Settings:
    DEBUG = True
    SECRET_KEY = "alh-medical-super-secret-key-change-in-production-2024"
    DATABASE_URL = "sqlite+aiosqlite:///alh_medical.db"
    ALGORITHM = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES = 5
    REFRESH_TOKEN_EXPIRE_DAYS = 7
    ALLOWED_ORIGINS = "http://localhost:3000"
    ENCRYPTION_KEY = "alh-medical-encryption-key-change-in-production-2024"

settings = Settings()