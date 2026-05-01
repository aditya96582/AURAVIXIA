"""
User management endpoints
"""

from typing import Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from datetime import datetime

from app.core.database import get_db
from app.models.user import User
from app.services.auth_service import AuthService
from app.api.v1.endpoints.auth import get_current_user

router = APIRouter()

class UpdateProfileRequest(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    date_of_birth: Optional[datetime] = None
    locale: Optional[str] = None
    timezone: Optional[str] = None
    accessibility_prefs: Optional[Dict[str, Any]] = None

@router.get("/profile")
async def get_profile(current_user: User = Depends(get_current_user)):
    """Get user profile"""
    return current_user.to_dict()

@router.patch("/profile")
async def update_profile(
    updates: UpdateProfileRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update user profile"""
    update_data = updates.dict(exclude_unset=True)
    
    for field, value in update_data.items():
        if hasattr(current_user, field):
            setattr(current_user, field, value)
    
    current_user.updated_at = datetime.utcnow()
    await db.commit()
    await db.refresh(current_user)
    
    return current_user.to_dict()

@router.get("/medical-intake")
async def get_medical_intake(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get medical intake information"""
    auth_service = AuthService(db)
    intake = await auth_service.get_medical_intake(current_user.id)
    
    if not intake:
        return {"message": "No medical intake found"}
    
    return {
        "conditions": intake.conditions,
        "primary_concern": intake.primary_concern,
        "severity_score": intake.severity_score,
        "light_sensitivity": intake.light_sensitivity,
        "sound_sensitivity": intake.sound_sensitivity,
        "vr_sensitivity": intake.vr_sensitivity,
        "recent_surgery": intake.recent_surgery,
        "pregnancy_status": intake.pregnancy_status,
        "photosensitive_medications": intake.photosensitive_medications,
        "updated_at": intake.updated_at
    }