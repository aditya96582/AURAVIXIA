#!/usr/bin/env python3
"""
ALH Medical Backend API
Comprehensive medical application backend with full functionality
"""

import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Depends, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import uvicorn
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import structlog
import random

from app.core.config import settings
from app.core.database import init_db, get_db
from app.core.security import create_access_token, create_refresh_token, verify_token
from app.api.v1.router import api_router
from app.services.dummy_data import DummyDataService
from app.models.user import User
from app.models.session import VitalReading

# Configure logging
logger = structlog.get_logger()

# WebSocket connection manager for real-time vitals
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

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting ALH Medical Backend...")
    
    # Initialize database
    await init_db()
    
    # Check if we need to populate dummy data
    async for db in get_db():
        result = await db.execute(select(User).limit(1))
        if not result.scalar_one_or_none():
            logger.info("No users found, populating dummy data...")
            await DummyDataService.populate_all_dummy_data(db)
        break
    
    logger.info("Backend startup complete")
    yield
    
    # Shutdown
    logger.info("Shutting down ALH Medical Backend...")

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Clinical-grade medical web application backend",
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBearer()

# Include API routes
app.include_router(api_router, prefix=settings.API_V1_STR)

# Mock vital data generator for WebSocket
async def generate_mock_vitals(user_id: str):
    """Generate realistic mock vital signs"""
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
        await asyncio.sleep(settings.VITAL_UPDATE_INTERVAL)

# WebSocket endpoint for real-time vitals
@app.websocket("/api/v1/vitals/stream")
async def websocket_endpoint(websocket: WebSocket, user_id: str = None):
    await manager.connect(websocket, user_id)
    
    # Start generating mock vitals if user_id provided
    vital_task = None
    if user_id:
        vital_task = asyncio.create_task(generate_mock_vitals(user_id))
    
    try:
        while True:
            # Listen for client messages
            data = await websocket.receive_text()
            message = json.loads(data)
            
            if message.get("type") == "emergency_stop":
                # Handle emergency stop
                await manager.broadcast(json.dumps({
                    "type": "emergency_stop",
                    "reason": message.get("reason"),
                    "timestamp": datetime.now().isoformat()
                }))
                
            elif message.get("type") == "start_session":
                # Handle session start
                await manager.send_personal_message(json.dumps({
                    "type": "session_started",
                    "sessionId": message.get("sessionId")
                }), user_id or "unknown")
                
    except WebSocketDisconnect:
        manager.disconnect(websocket, user_id)
        if vital_task:
            vital_task.cancel()

# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error("Unhandled exception", exc_info=exc, path=request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )

# Health check
@app.get("/health")
async def health_check():
    return {
        "status": "healthy", 
        "timestamp": datetime.now().isoformat(),
        "version": settings.VERSION,
        "environment": "development"
    }

# Root endpoint
@app.get("/")
async def root():
    return {
        "message": "ALH Medical API",
        "version": settings.VERSION,
        "docs": "/docs",
        "health": "/health"
    }

if __name__ == "__main__":
    print("Starting ALH Medical Backend...")
    print(f"API Documentation: http://localhost:8000{settings.API_V1_STR}/docs")
    print("Frontend should connect to: http://localhost:8000")
    print("Demo credentials: demo@alh.com / demo123")
    print("WebSocket endpoint: ws://localhost:8000/api/v1/vitals/stream")
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )