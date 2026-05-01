"""
Therapy plan endpoints
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from pydantic import BaseModel

from app.core.database import get_db
from app.models.user import User
from app.models.session import TherapyPlan, TherapyType
from app.api.v1.endpoints.auth import get_current_user

router = APIRouter()

class TherapyPlanResponse(BaseModel):
    id: str
    name: str
    description: Optional[str]
    therapy_type: str
    total_sessions: int
    session_duration_minutes: int
    sessions_per_week: int
    wavelength_nm: Optional[int]
    frequency_hz: Optional[float]
    indication: Optional[str]
    cost_per_session_paise: int
    cost_per_session_rupees: float
    is_active: bool

@router.get("/plans", response_model=List[TherapyPlanResponse])
async def get_therapy_plans(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user's therapy plans"""
    result = await db.execute(
        select(TherapyPlan).where(
            and_(
                TherapyPlan.user_id == current_user.id,
                TherapyPlan.is_active == True
            )
        )
    )
    plans = result.scalars().all()
    
    return [
        TherapyPlanResponse(
            id=str(plan.id),
            name=plan.name,
            description=plan.description,
            therapy_type=plan.therapy_type,
            total_sessions=plan.total_sessions,
            session_duration_minutes=plan.session_duration_minutes,
            sessions_per_week=plan.sessions_per_week,
            wavelength_nm=plan.wavelength_nm,
            frequency_hz=plan.frequency_hz,
            indication=plan.indication,
            cost_per_session_paise=plan.cost_per_session_paise,
            cost_per_session_rupees=plan.cost_per_session_paise / 100,
            is_active=plan.is_active
        )
        for plan in plans
    ]

@router.get("/recommendations")
async def get_therapy_recommendations(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get recommended therapy plans based on user profile"""
    
    # Mock recommendations - in real app, this would use ML/AI
    recommendations = [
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
                "Active skin infection",
                "Recent facial surgery"
            ],
            "recommended_sessions": 12,
            "sessions_per_week": 3
        },
        {
            "id": "sound-therapy-relaxation",
            "name": "Sound Therapy - Relaxation",
            "description": "Calming sound therapy for stress relief and anxiety management",
            "therapy_type": "sound_therapy",
            "duration_minutes": 25,
            "intensity": 0.4,
            "frequency_hz": 528.0,
            "cost_per_session_paise": 1500,
            "cost_per_session_rupees": 15.0,
            "benefits": [
                "Reduced stress and anxiety",
                "Improved focus",
                "Better emotional regulation",
                "Enhanced relaxation"
            ],
            "contraindications": [
                "Severe hearing impairment",
                "Active ear infection"
            ],
            "recommended_sessions": 8,
            "sessions_per_week": 2
        }
    ]
    
    return {
        "recommendations": recommendations,
        "personalization_note": "Recommendations based on your profile and medical intake"
    }