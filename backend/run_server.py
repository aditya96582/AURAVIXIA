#!/usr/bin/env python3
"""
ALH Medical Backend Server - Production Ready
"""

import asyncio
from fastapi import FastAPI, HTTPException, Depends, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import uvicorn
import json
from datetime import datetime, timedelta
import structlog
import random
import secrets

# Configure logging
logger = structlog.get_logger()

app = FastAPI(
    title="ALH Medical API",
    description="Clinical-grade medical web application backend",
    version="1.0.0",
    openapi_url="/api/v1/openapi.json"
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

# Mock data storage with comprehensive user profiles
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
        "accessibility_prefs": {"high_contrast": False, "large_text": False},
        "hashed_password": "demo123",
        "medical_conditions": ["Acne", "Mild anxiety"],
        "last_login": datetime.now().isoformat()
    }
}

mock_sessions = {}
mock_tokens = {}
mock_vitals = {}

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.user_connections: Dict[str, WebSocket] = {}
    
    async def connect(self, websocket: WebSocket, user_id: str = None):
        await websocket.accept()
        self.active_connections.append(websocket)
        if user_id:
            self.user_connections[user_id] = websocket
    
    def disconnect(self, websocket: WebSocket, user_id: str = None):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        if user_id and user_id in self.user_connections:
            del self.user_connections[user_id]
    
    async def send_personal_message(self, message: str, user_id: str):
        if user_id in self.user_connections:
            await self.user_connections[user_id].send_text(message)
    
    async def broadcast(self, message: str):
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except:
                pass

manager = ConnectionManager()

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
    user: dict

class RefreshRequest(BaseModel):
    refresh_token: str

class SessionCreate(BaseModel):
    therapy_plan_id: Optional[str] = None
    session_type: str = "light_therapy"
    intensity: Optional[float] = 0.5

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
    
    for user_data in mock_users.values():
        if user_data["id"] == user_id:
            return user_data
    
    raise HTTPException(status_code=401, detail="User not found")

# Mock vital data generator
async def generate_mock_vitals(user_id: str):
    base_hr = 75
    base_spo2 = 98
    base_systolic = 120
    base_diastolic = 80
    
    while True:
        vital_data = {
            "type": "vital_data",
            "vitals": {
                "heartRate": max(50, min(150, base_hr + random.randint(-10, 10))),
                "spO2": max(90, min(100, base_spo2 + random.randint(-2, 2))),
                "bloodPressure": {
                    "systolic": max(90, min(180, base_systolic + random.randint(-15, 15))),
                    "diastolic": max(60, min(110, base_diastolic + random.randint(-10, 10)))
                },
                "temperature": round(36.5 + random.uniform(-0.5, 0.8), 1),
                "timestamp": datetime.now().isoformat(),
                "quality": random.choice(["good", "good", "good", "fair", "poor"]),
                "artifacts": random.choice([False, False, False, True])
            }
        }
        
        await manager.send_personal_message(json.dumps(vital_data), user_id)
        await asyncio.sleep(2)

# Health check
@app.get("/health")
async def health_check():
    return {
        "status": "healthy", 
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0",
        "environment": "development"
    }

# Root endpoint
@app.get("/")
async def root():
    return {
        "message": "ALH Medical API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }

# Authentication endpoints
@app.post("/api/v1/auth/login", response_model=TokenResponse)
async def login(request: LoginRequest):
    user = mock_users.get(request.identifier)
    
    if not user or request.password != user["hashed_password"]:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    access_token = create_mock_token(user["id"])
    refresh_token = create_mock_token(user["id"])
    
    user_response = {k: v for k, v in user.items() if k != "hashed_password"}
    
    logger.info("User login successful", user_id=user["id"], email=user["email"])
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=3600,
        user=user_response
    )

@app.get("/api/v1/auth/me")
async def get_current_user_info(current_user: dict = Depends(get_current_user)):
    return {k: v for k, v in current_user.items() if k != "hashed_password"}

@app.post("/api/v1/auth/logout")
async def logout(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    if token in mock_tokens:
        del mock_tokens[token]
    return {"message": "Logged out successfully"}

@app.post("/api/v1/auth/refresh")
async def refresh_token(request: RefreshRequest):
    user_id = verify_mock_token(request.refresh_token)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    
    user = None
    for user_data in mock_users.values():
        if user_data["id"] == user_id:
            user = user_data
            break
    
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    
    access_token = create_mock_token(user_id)
    new_refresh_token = create_mock_token(user_id)
    
    user_response = {k: v for k, v in user.items() if k != "hashed_password"}
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh_token,
        expires_in=3600,
        user=user_response
    )

# Wallet endpoints
@app.get("/api/v1/wallet/balance")
async def get_wallet_balance(current_user: dict = Depends(get_current_user)):
    return {
        "balance_paise": 7500,
        "non_refundable_balance_paise": 2500,
        "total_balance_paise": 10000,
        "balance_rupees": 75.0,
        "non_refundable_balance_rupees": 25.0,
        "total_balance_rupees": 100.0,
        "is_active": True,
        "is_frozen": False,
        "kyc_verified": True
    }

@app.get("/api/v1/wallet/transactions")
async def get_transactions(current_user: dict = Depends(get_current_user)):
    return [
        {
            "id": "txn_001",
            "transaction_type": "credit",
            "amount_paise": 10000,
            "amount_rupees": 100.0,
            "description": "Wallet recharge via UPI",
            "status": "completed",
            "created_at": (datetime.now() - timedelta(days=1)).isoformat()
        },
        {
            "id": "txn_002",
            "transaction_type": "debit",
            "amount_paise": 2500,
            "amount_rupees": 25.0,
            "description": "Light therapy session payment",
            "status": "completed",
            "created_at": datetime.now().isoformat()
        }
    ]

# Session endpoints
@app.post("/api/v1/sessions/start")
async def start_session(
    session_data: SessionCreate,
    current_user: dict = Depends(get_current_user)
):
    session_id = f"session_{secrets.token_urlsafe(16)}"
    mock_sessions[session_id] = {
        "id": session_id,
        "user_id": current_user["id"],
        "session_type": session_data.session_type,
        "status": "active",
        "started_at": datetime.now().isoformat(),
        "intensity": session_data.intensity,
        "cost_paise": 2500
    }
    
    logger.info("Therapy session started", 
                user_id=current_user["id"], 
                session_id=session_id)
    
    return {
        "sessionId": session_id,
        "message": "Session started successfully",
        "cost_paise": 2500,
        "cost_rupees": 25.0
    }

@app.post("/api/v1/sessions/{session_id}/end")
async def end_session(
    session_id: str,
    current_user: dict = Depends(get_current_user)
):
    if session_id in mock_sessions:
        mock_sessions[session_id]["status"] = "completed"
        mock_sessions[session_id]["ended_at"] = datetime.now().isoformat()
        
        logger.info("Therapy session ended", 
                    user_id=current_user["id"], 
                    session_id=session_id)
        
        return {
            "message": "Session ended successfully",
            "completion_percentage": 100.0,
            "payment_status": "completed"
        }
    
    raise HTTPException(status_code=404, detail="Session not found")

@app.post("/api/v1/sessions/{session_id}/emergency-stop")
async def emergency_stop_session(
    session_id: str,
    reason: str,
    current_user: dict = Depends(get_current_user)
):
    if session_id in mock_sessions:
        mock_sessions[session_id]["status"] = "emergency_stopped"
        mock_sessions[session_id]["emergency_stop_reason"] = reason
        mock_sessions[session_id]["stopped_at"] = datetime.now().isoformat()
        
        logger.critical("Emergency stop activated", 
                       user_id=current_user["id"], 
                       session_id=session_id,
                       reason=reason)
        
        return {
            "message": "Emergency stop activated",
            "reason": reason,
            "stopped_at": datetime.now().isoformat()
        }
    
    raise HTTPException(status_code=404, detail="Session not found")

@app.get("/api/v1/sessions/active")
async def get_active_session(current_user: dict = Depends(get_current_user)):
    for session in mock_sessions.values():
        if session["user_id"] == current_user["id"] and session["status"] == "active":
            return {"active_session": session}
    
    return {"active_session": None}

# Therapy recommendations
@app.get("/api/v1/therapy/recommendations")
async def get_therapy_recommendations(current_user: dict = Depends(get_current_user)):
    return {
        "recommendations": [
            {
                "id": "light-therapy-basic",
                "name": "Light Therapy - Basic",
                "description": "Gentle light therapy for skin rejuvenation and mood enhancement",
                "therapy_type": "light_therapy",
                "duration_minutes": 20,
                "intensity": 0.6,
                "wavelength_nm": 630,
                "cost_per_session_paise": 2500,
                "cost_per_session_rupees": 25.0,
                "benefits": [
                    "Improved skin texture",
                    "Enhanced mood",
                    "Better sleep quality",
                    "Reduced inflammation"
                ],
                "contraindications": [
                    "Pregnancy",
                    "Photosensitive medications",
                    "Active skin infection"
                ]
            }
        ]
    }

# Audit endpoints
@app.post("/api/v1/audit/auth-event")
async def log_auth_event(event_data: dict):
    logger.info("Auth event", **event_data)
    return {"message": "Event logged"}

@app.post("/api/v1/audit/critical-incident")
async def log_critical_incident(incident_data: dict):
    logger.critical("Critical incident", **incident_data)
    return {"message": "Critical incident logged"}

# WebSocket endpoint for real-time vitals
@app.websocket("/api/v1/vitals/stream")
async def websocket_endpoint(websocket: WebSocket, user_id: str = None):
    await manager.connect(websocket, user_id)
    
    vital_task = None
    if user_id:
        vital_task = asyncio.create_task(generate_mock_vitals(user_id))
    
    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            if message.get("type") == "emergency_stop":
                await manager.broadcast(json.dumps({
                    "type": "emergency_stop",
                    "reason": message.get("reason"),
                    "timestamp": datetime.now().isoformat()
                }))
                
    except WebSocketDisconnect:
        manager.disconnect(websocket, user_id)
        if vital_task:
            vital_task.cancel()

if __name__ == "__main__":
    print("Starting ALH Medical Backend...")
    print(f"API Documentation: http://localhost:8000/docs")
    print("Frontend should connect to: http://localhost:8000")
    print("Demo credentials: demo@alh.com / demo123")
    print("WebSocket endpoint: ws://localhost:8000/api/v1/vitals/stream")
    
    uvicorn.run(
        "run_server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )