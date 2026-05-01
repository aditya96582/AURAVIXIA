#!/usr/bin/env python3
"""
Simple mock backend for ALH Medical App testing
Provides basic authentication and API endpoints without database dependencies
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
    title="ALH Medical API (Mock)",
    description="Mock backend for testing ALH Medical frontend",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBearer()

# Mock data storage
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
        "hashed_password": "demo123"  # In real app, this would be hashed
    }
}

mock_sessions = {}
mock_tokens = {}

# Pydantic models
class LoginRequest(BaseModel):
    identifier: str
    password: Optional[str] = None
    otp: Optional[str] = None
    totp_code: Optional[str] = None

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: Dict[str, Any]

class RefreshRequest(BaseModel):
    refresh_token: str

# Helper functions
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

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    user_id = verify_mock_token(token)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    
    # Find user by ID
    for user_data in mock_users.values():
        if user_data["id"] == user_id:
            return user_data
    
    raise HTTPException(status_code=401, detail="User not found")

# Health check
@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

# Authentication endpoints
@app.post("/api/v1/auth/login", response_model=TokenResponse)
async def login(request: LoginRequest):
    """Mock login endpoint"""
    user = mock_users.get(request.identifier)
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Simple password check (in real app, use proper hashing)
    if request.password != user["hashed_password"]:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Generate tokens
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
async def get_current_user_info(current_user: dict = Depends(get_current_user)):
    """Get current user information"""
    return {k: v for k, v in current_user.items() if k != "hashed_password"}

@app.post("/api/v1/auth/logout")
async def logout(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Mock logout endpoint"""
    token = credentials.credentials
    if token in mock_tokens:
        del mock_tokens[token]
    return {"message": "Logged out successfully"}

@app.post("/api/v1/auth/refresh")
async def refresh_token(request: RefreshRequest):
    """Mock token refresh"""
    user_id = verify_mock_token(request.refresh_token)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    
    # Generate new tokens
    access_token = create_mock_token(user_id)
    new_refresh_token = create_mock_token(user_id)
    
    # Find user
    user = None
    for user_data in mock_users.values():
        if user_data["id"] == user_id:
            user = user_data
            break
    
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    
    user_response = {k: v for k, v in user.items() if k != "hashed_password"}
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh_token,
        expires_in=3600,
        user=user_response
    )

# Session endpoints
@app.post("/api/v1/sessions/start")
async def start_session(
    plan_data: dict,
    current_user: dict = Depends(get_current_user)
):
    """Mock session start"""
    session_id = f"session_{secrets.token_urlsafe(16)}"
    mock_sessions[session_id] = {
        "id": session_id,
        "user_id": current_user["id"],
        "plan_id": plan_data.get("planId", "default"),
        "started_at": datetime.now().isoformat(),
        "status": "active"
    }
    return {"sessionId": session_id}

@app.post("/api/v1/sessions/{session_id}/end")
async def end_session(
    session_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Mock session end"""
    if session_id in mock_sessions:
        mock_sessions[session_id]["status"] = "completed"
        mock_sessions[session_id]["ended_at"] = datetime.now().isoformat()
    return {"message": "Session ended"}

# Audit endpoints (for logging)
@app.post("/api/v1/audit/auth-event")
async def log_auth_event(event_data: dict):
    """Mock audit logging"""
    print(f"AUDIT: {event_data}")
    return {"message": "Event logged"}

@app.post("/api/v1/audit/critical-incident")
async def log_critical_incident(incident_data: dict):
    """Mock critical incident logging"""
    print(f"CRITICAL INCIDENT: {incident_data}")
    return {"message": "Incident logged"}

# Wallet endpoints
@app.get("/api/v1/wallet/balance")
async def get_wallet_balance(current_user: dict = Depends(get_current_user)):
    """Mock wallet balance"""
    return {
        "balance": 5000,  # ₹50.00
        "non_refundable_balance": 2500,  # ₹25.00
        "currency": "INR"
    }

# Mock vital data WebSocket would go here, but for simplicity using mock data in frontend

if __name__ == "__main__":
    print("Starting ALH Medical Mock Backend...")
    print("Frontend should connect to: http://localhost:8000")
    print("Demo credentials: demo@alh.com / demo123")
    
    uvicorn.run(
        "simple_main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )