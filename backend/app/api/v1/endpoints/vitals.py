"""
Vital monitoring endpoints
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, and_
from pydantic import BaseModel
from datetime import datetime, timedelta

from app.core.database import get_db
from app.models.user import User
from app.models.session import VitalReading, Session
from app.api.v1.endpoints.auth import get_current_user

router = APIRouter()

class VitalReadingCreate(BaseModel):
    session_id: str
    heart_rate: Optional[int] = None
    spo2: Optional[float] = None
    systolic_bp: Optional[int] = None
    diastolic_bp: Optional[int] = None
    temperature_celsius: Optional[float] = None
    respiratory_rate: Optional[int] = None
    signal_quality: str = "good"
    artifacts_detected: bool = False
    device_id: Optional[str] = None

class VitalReadingResponse(BaseModel):
    id: str
    heart_rate: Optional[int]
    spo2: Optional[float]
    systolic_bp: Optional[int]
    diastolic_bp: Optional[int]
    temperature_celsius: Optional[float]
    respiratory_rate: Optional[int]
    signal_quality: str
    artifacts_detected: bool
    recorded_at: datetime
    device_id: Optional[str]

@router.post("/record")
async def record_vital_reading(
    vital_data: VitalReadingCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Record a vital reading during a session"""
    
    # Verify session belongs to user and is active
    result = await db.execute(
        select(Session).where(
            and_(
                Session.id == vital_data.session_id,
                Session.user_id == current_user.id
            )
        )
    )
    session = result.scalar_one_or_none()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    # Create vital reading
    vital_reading = VitalReading(
        session_id=vital_data.session_id,
        user_id=current_user.id,
        heart_rate=vital_data.heart_rate,
        spo2=vital_data.spo2,
        systolic_bp=vital_data.systolic_bp,
        diastolic_bp=vital_data.diastolic_bp,
        temperature_celsius=vital_data.temperature_celsius,
        respiratory_rate=vital_data.respiratory_rate,
        signal_quality=vital_data.signal_quality,
        artifacts_detected=vital_data.artifacts_detected,
        device_id=vital_data.device_id,
        sensor_type="PPG+ECG"
    )
    
    db.add(vital_reading)
    await db.commit()
    await db.refresh(vital_reading)
    
    return {
        "id": str(vital_reading.id),
        "message": "Vital reading recorded successfully",
        "recorded_at": vital_reading.recorded_at
    }

@router.get("/latest")
async def get_latest_vitals(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get latest vital readings for user"""
    
    result = await db.execute(
        select(VitalReading)
        .where(VitalReading.user_id == current_user.id)
        .order_by(desc(VitalReading.recorded_at))
        .limit(1)
    )
    latest_vital = result.scalar_one_or_none()
    
    if not latest_vital:
        return {"message": "No vital readings found"}
    
    return VitalReadingResponse(
        id=str(latest_vital.id),
        heart_rate=latest_vital.heart_rate,
        spo2=latest_vital.spo2,
        systolic_bp=latest_vital.systolic_bp,
        diastolic_bp=latest_vital.diastolic_bp,
        temperature_celsius=latest_vital.temperature_celsius,
        respiratory_rate=latest_vital.respiratory_rate,
        signal_quality=latest_vital.signal_quality,
        artifacts_detected=latest_vital.artifacts_detected,
        recorded_at=latest_vital.recorded_at,
        device_id=latest_vital.device_id
    )

@router.get("/history", response_model=List[VitalReadingResponse])
async def get_vital_history(
    hours: int = 24,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get vital reading history"""
    
    start_time = datetime.utcnow() - timedelta(hours=hours)
    
    result = await db.execute(
        select(VitalReading)
        .where(
            and_(
                VitalReading.user_id == current_user.id,
                VitalReading.recorded_at >= start_time
            )
        )
        .order_by(desc(VitalReading.recorded_at))
        .limit(limit)
    )
    vitals = result.scalars().all()
    
    return [
        VitalReadingResponse(
            id=str(vital.id),
            heart_rate=vital.heart_rate,
            spo2=vital.spo2,
            systolic_bp=vital.systolic_bp,
            diastolic_bp=vital.diastolic_bp,
            temperature_celsius=vital.temperature_celsius,
            respiratory_rate=vital.respiratory_rate,
            signal_quality=vital.signal_quality,
            artifacts_detected=vital.artifacts_detected,
            recorded_at=vital.recorded_at,
            device_id=vital.device_id
        )
        for vital in vitals
    ]

@router.get("/summary")
async def get_vital_summary(
    hours: int = 24,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get vital signs summary statistics"""
    
    start_time = datetime.utcnow() - timedelta(hours=hours)
    
    result = await db.execute(
        select(VitalReading)
        .where(
            and_(
                VitalReading.user_id == current_user.id,
                VitalReading.recorded_at >= start_time,
                VitalReading.signal_quality.in_(["good", "fair"])
            )
        )
    )
    vitals = result.scalars().all()
    
    if not vitals:
        return {"message": "No vital data available for the specified period"}
    
    # Calculate statistics
    heart_rates = [v.heart_rate for v in vitals if v.heart_rate]
    spo2_values = [v.spo2 for v in vitals if v.spo2]
    systolic_values = [v.systolic_bp for v in vitals if v.systolic_bp]
    diastolic_values = [v.diastolic_bp for v in vitals if v.diastolic_bp]
    
    def calc_stats(values):
        if not values:
            return None
        return {
            "min": min(values),
            "max": max(values),
            "avg": sum(values) / len(values),
            "count": len(values)
        }
    
    return {
        "period_hours": hours,
        "total_readings": len(vitals),
        "heart_rate": calc_stats(heart_rates),
        "spo2": calc_stats(spo2_values),
        "systolic_bp": calc_stats(systolic_values),
        "diastolic_bp": calc_stats(diastolic_values),
        "data_quality": {
            "good_readings": len([v for v in vitals if v.signal_quality == "good"]),
            "fair_readings": len([v for v in vitals if v.signal_quality == "fair"]),
            "poor_readings": len([v for v in vitals if v.signal_quality == "poor"]),
            "artifacts_detected": len([v for v in vitals if v.artifacts_detected])
        }
    }