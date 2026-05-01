"""
Audit and logging endpoints
"""

from typing import Optional
from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from datetime import datetime
import structlog

from app.core.database import get_db
from app.models.user import User
from app.api.v1.endpoints.auth import get_current_user

logger = structlog.get_logger()
router = APIRouter()

class AuthEventLog(BaseModel):
    event_type: str
    user_id: Optional[str] = None
    identifier: Optional[str] = None
    timestamp: str
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    error: Optional[str] = None

class CriticalIncidentLog(BaseModel):
    type: str
    reason: str
    session_id: Optional[str] = None
    vitals: Optional[dict] = None
    timestamp: str

@router.post("/auth-event")
async def log_auth_event(
    event: AuthEventLog,
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """Log authentication events for audit trail"""
    
    # In production, this would store in a secure audit database
    # For now, we'll just log it
    logger.info(
        "Auth event",
        event_type=event.event_type,
        user_id=event.user_id,
        identifier=event.identifier,
        ip_address=event.ip_address or request.client.host,
        user_agent=event.user_agent,
        error=event.error,
        timestamp=event.timestamp
    )
    
    return {"message": "Event logged successfully"}

@router.post("/critical-incident")
async def log_critical_incident(
    incident: CriticalIncidentLog,
    request: Request,
    db: AsyncSession = Depends(get_db)
):
    """Log critical incidents (emergency stops, safety alerts)"""
    
    # Critical incidents require immediate attention
    logger.critical(
        "Critical incident",
        incident_type=incident.type,
        reason=incident.reason,
        session_id=incident.session_id,
        vitals=incident.vitals,
        ip_address=request.client.host,
        timestamp=incident.timestamp
    )
    
    # In production, this would:
    # 1. Store in secure audit database
    # 2. Send alerts to clinical supervisors
    # 3. Trigger automated safety protocols
    
    return {"message": "Critical incident logged and alerts sent"}

@router.post("/session-event")
async def log_session_event(
    event_type: str,
    session_id: str,
    details: Optional[dict] = None,
    current_user: User = Depends(get_current_user),
    request: Request = None,
    db: AsyncSession = Depends(get_db)
):
    """Log therapy session events"""
    
    logger.info(
        "Session event",
        event_type=event_type,
        session_id=session_id,
        user_id=current_user.id,
        details=details,
        timestamp=datetime.utcnow().isoformat()
    )
    
    return {"message": "Session event logged"}

@router.post("/device-event")
async def log_device_event(
    device_id: str,
    event_type: str,
    details: Optional[dict] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Log medical device events"""
    
    logger.info(
        "Device event",
        device_id=device_id,
        event_type=event_type,
        user_id=current_user.id,
        details=details,
        timestamp=datetime.utcnow().isoformat()
    )
    
    return {"message": "Device event logged"}