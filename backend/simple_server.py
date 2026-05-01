#!/usr/bin/env python3
"""
Simple ALH Medical Backend Server
"""

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import Optional, Dict, Any
import uvicorn
import json
from datetime import datetime, timedelta
import secrets

app = FastAPI(
    title="ALH Medical API",
    description="Medical application backend",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBearer()

# Mock data
mock_users = {
    "demo@alh.com": {
        "id": "demo-user-123",
        "email": "demo@alh.com",
        "mobile": "+919876543210",
        "first_name": "Demo",
        "last_name": "User",
        "role": "user",
        "is_verified": True,
        "is_2fa_enabled": False,
        "locale": "en",
        "accessibility_prefs": {},
        "hashed_password": "demo123"
    }
}

mock_tokens = {}

class LoginRequest(BaseModel):
    identifier: str
    password: Optional[str] = None

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: dict

def create_mock_token(user_id: str) -> str:
    token = f"mock_token_{secrets.token_urlsafe(32)}"
    mock_tokens[token] = {
        "user_id": user_id,
        "expires": datetime.now() + timedelta(hours=1)
    }
    return token

def verify_mock_token(token: str) -> Optional[str]:
    if token in mock_tokens:
        token_data = mock_tokens[token]
        if datetime.now() < token_data["expires"]:
            return token_data["user_id"]
        else:
            del mock_tokens[token]
    return None

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.post("/api/v1/auth/login", response_model=TokenResponse)
async def login(request: LoginRequest):
    user = mock_users.get(request.identifier)
    
    if not user or request.password != user["hashed_password"]:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    access_token = create_mock_token(user["id"])
    refresh_token = create_mock_token(user["id"])
    
    user_response = {k: v for k, v in user.items() if k != "hashed_password"}
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=3600,
        user=user_response
    )

@app.get("/api/v1/auth/me")
async def get_current_user_info(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    user_id = verify_mock_token(token)
    
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    for user_data in mock_users.values():
        if user_data["id"] == user_id:
            return {k: v for k, v in user_data.items() if k != "hashed_password"}
    
    raise HTTPException(status_code=401, detail="User not found")

@app.post("/api/v1/auth/logout")
async def logout(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    if token in mock_tokens:
        del mock_tokens[token]
    return {"message": "Logged out successfully"}

@app.get("/api/v1/wallet/balance")
async def get_wallet_balance(credentials: HTTPAuthorizationCredentials = Depends(security)):
    return {
        "balance_paise": 5000,
        "non_refundable_balance_paise": 2500,
        "total_balance_paise": 7500,
        "balance_rupees": 50.0,
        "non_refundable_balance_rupees": 25.0,
        "total_balance_rupees": 75.0,
        "is_active": True,
        "is_frozen": False,
        "kyc_verified": True
    }

if __name__ == "__main__":
    print("Starting ALH Medical Backend...")
    print("Frontend should connect to: http://localhost:8000")
    print("Demo credentials: demo@alh.com / demo123")
    
    uvicorn.run(
        "simple_server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )