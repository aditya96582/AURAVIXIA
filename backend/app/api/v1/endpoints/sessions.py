"""
Therapy session endpoints
"""

from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, and_
from pydantic import BaseModel
import structlog

from app.core.database import get_db
from app.core.config import settings
from app.models.user import User
from app.models.session import Session, SessionStatus, TherapyType, TherapyPlan, VitalReading
from app.models.wallet import Wallet
from app.api.v1.endpoints.auth import get_current_user
from app.api.v1.endpoints.wallet import debit_wallet

logger = structlog.get_logger()
router = APIRouter()

# Pydantic models
class SessionCreate(BaseModel):
    therapy_plan_id: Optional[str] = None
    session_type: TherapyType = TherapyType.LIGHT_THERAPY
    scheduled_start: Optional[datetime] = None
    intensity: Optional[float] = 0.5
    wavelength_nm: Optional[int] = 630
    frequency_hz: Optional[float] = None

class SessionResponse(BaseModel):
    id: str
    status: str
    session_type: str
    scheduled_start: Optional[datetime]
    actual_start: Optional[datetime]
    actual_end: Optional[datetime]
    duration_minutes: Optional[int]
    intensity: Optional[float]
    wavelength_nm: Optional[int]
    frequency_hz: Optional[float]
    completion_percentage: float
    user_rating: Optional[int]
    user_feedback: Optional[str]
    cost_paise: Optional[int]
    cost_rupees: Optional[float]
    payment_status: str
    emergency_stop_reason: Optional[str]
    created_at: datetime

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

class SessionFeedback(BaseModel):
    rating: int  # 1-5 stars
    feedback: Optional[str] = None

@router.post("/start", response_model=dict)
async def start_session(
    session_data: SessionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Start a new therapy session"""
    
    # Check if user has an active session
    result = await db.execute(
        select(Session).where(
            and_(
                Session.user_id == current_user.id,
                Session.status.in_([SessionStatus.ACTIVE, SessionStatus.PAUSED])
            )
        )
    )
    active_session = result.scalar_one_or_none()
    
    if active_session:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User already has an active session"
        )
    
    # Get therapy plan if specified
    therapy_plan = None
    if session_data.therapy_plan_id:
        result = await db.execute(
            select(TherapyPlan).where(
                and_(
                    TherapyPlan.id == session_data.therapy_plan_id,
                    TherapyPlan.user_id == current_user.id,
                    TherapyPlan.is_active == True
                )
            )
        )
        therapy_plan = result.scalar_one_or_none()
        
        if not therapy_plan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Therapy plan not found"
            )
    
    # Calculate session cost
    if therapy_plan:
        cost_paise = therapy_plan.cost_per_session_paise
        duration_minutes = therapy_plan.session_duration_minutes
        intensity = session_data.intensity or 0.5
        wavelength_nm = therapy_plan.wavelength_nm
        frequency_hz = therapy_plan.frequency_hz
    else:
        # Default pricing for ad-hoc sessions
        cost_paise = 2500  # ₹25
        duration_minutes = 20
        intensity = session_data.intensity or 0.5
        wavelength_nm = session_data.wavelength_nm or 630
        frequency_hz = session_data.frequency_hz
    
    # Check wallet balance
    result = await db.execute(
        select(Wallet).where(Wallet.user_id == current_user.id)
    )
    wallet = result.scalar_one_or_none()
    
    if not wallet or wallet.total_balance_paise < cost_paise:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Insufficient wallet balance"
        )
    
    # Create session
    session = Session(
        user_id=current_user.id,
        therapy_plan_id=session_data.therapy_plan_id,
        session_type=session_data.session_type,
        status=SessionStatus.ACTIVE,
        scheduled_start=session_data.scheduled_start or datetime.utcnow(),
        actual_start=datetime.utcnow(),
        duration_minutes=duration_minutes,
        intensity=intensity,
        wavelength_nm=wavelength_nm,
        frequency_hz=frequency_hz,
        cost_paise=cost_paise,
        payment_status="pending",
        device_id=f"ALH-DEVICE-{hash(current_user.id) % 10000:04d}",
        device_firmware="v2.1.3"
    )
    
    db.add(session)
    await db.commit()
    await db.refresh(session)
    
    logger.info("Therapy session started", 
                user_id=current_user.id, 
                session_id=session.id,
                session_type=session_data.session_type)
    
    return {
        "sessionId": str(session.id),
        "message": "Session started successfully",
        "cost_paise": cost_paise,
        "cost_rupees": cost_paise / 100,
        "duration_minutes": duration_minutes,
        "device_id": session.device_id
    }

@router.post("/{session_id}/end")
async def end_session(
    session_id: str,
    feedback: Optional[SessionFeedback] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """End a therapy session"""
    
    # Get session
    result = await db.execute(
        select(Session).where(
            and_(
                Session.id == session_id,
                Session.user_id == current_user.id,
                Session.status == SessionStatus.ACTIVE
            )
        )
    )
    session = result.scalar_one_or_none()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active session not found"
        )
    
    # Calculate completion percentage
    if session.actual_start and session.duration_minutes:
        elapsed_minutes = (datetime.utcnow() - session.actual_start).total_seconds() / 60
        completion_percentage = min(100.0, (elapsed_minutes / session.duration_minutes) * 100)
    else:
        completion_percentage = 0.0
    
    # Update session
    session.status = SessionStatus.COMPLETED
    session.actual_end = datetime.utcnow()
    session.completion_percentage = completion_percentage
    
    if feedback:
        session.user_rating = feedback.rating
        session.user_feedback = feedback.feedback
    
    # Process payment if session completed successfully
    if completion_percentage >= 80.0:  # Minimum 80% completion for payment
        try:
            # Debit wallet (this would call the wallet debit endpoint)
            result = await db.execute(
                select(Wallet).where(Wallet.user_id == current_user.id)
            )
            wallet = result.scalar_one_or_none()
            
            if wallet and wallet.total_balance_paise >= session.cost_paise:
                # Debit wallet
                if wallet.balance_paise >= session.cost_paise:
                    wallet.balance_paise -= session.cost_paise
                else:
                    remaining = session.cost_paise - wallet.balance_paise
                    wallet.balance_paise = 0
                    wallet.non_refundable_balance_paise -= remaining
                
                session.payment_status = "completed"
                
                logger.info("Session payment processed", 
                           session_id=session.id,
                           amount_paise=session.cost_paise)
            else:
                session.payment_status = "failed"
                logger.warning("Session payment failed - insufficient balance", 
                              session_id=session.id)
        except Exception as e:
            session.payment_status = "failed"
            logger.error("Session payment processing error", 
                        session_id=session.id, 
                        error=str(e))
    else:
        session.payment_status = "cancelled"  # No charge for incomplete sessions
    
    await db.commit()
    
    logger.info("Therapy session ended", 
                user_id=current_user.id, 
                session_id=session.id,
                completion_percentage=completion_percentage,
                payment_status=session.payment_status)
    
    return {
        "message": "Session ended successfully",
        "completion_percentage": completion_percentage,
        "payment_status": session.payment_status,
        "cost_charged_paise": session.cost_paise if session.payment_status == "completed" else 0,
        "cost_charged_rupees": (session.cost_paise / 100) if session.payment_status == "completed" else 0
    }

@router.post("/{session_id}/emergency-stop")
async def emergency_stop_session(
    session_id: str,
    reason: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Emergency stop a therapy session"""
    
    # Get session
    result = await db.execute(
        select(Session).where(
            and_(
                Session.id == session_id,
                Session.user_id == current_user.id,
                Session.status == SessionStatus.ACTIVE
            )
        )
    )
    session = result.scalar_one_or_none()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active session not found"
        )
    
    # Update session with emergency stop
    session.status = SessionStatus.EMERGENCY_STOPPED
    session.actual_end = datetime.utcnow()
    session.emergency_stop_reason = reason
    session.emergency_stop_time = datetime.utcnow()
    session.payment_status = "cancelled"  # No charge for emergency stopped sessions
    
    # Calculate completion percentage
    if session.actual_start and session.duration_minutes:
        elapsed_minutes = (datetime.utcnow() - session.actual_start).total_seconds() / 60
        session.completion_percentage = min(100.0, (elapsed_minutes / session.duration_minutes) * 100)
    
    await db.commit()
    
    logger.critical("Emergency stop activated", 
                   user_id=current_user.id, 
                   session_id=session.id,
                   reason=reason)
    
    return {
        "message": "Emergency stop activated",
        "reason": reason,
        "stopped_at": session.emergency_stop_time.isoformat()
    }

@router.get("/", response_model=List[SessionResponse])
async def get_user_sessions(
    limit: int = 20,
    offset: int = 0,
    status_filter: Optional[SessionStatus] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user's therapy sessions"""
    
    query = select(Session).where(Session.user_id == current_user.id)
    
    if status_filter:
        query = query.where(Session.status == status_filter)
    
    query = query.order_by(desc(Session.created_at)).limit(limit).offset(offset)
    
    result = await db.execute(query)
    sessions = result.scalars().all()
    
    return [
        SessionResponse(
            id=str(session.id),
            status=session.status,
            session_type=session.session_type,
            scheduled_start=session.scheduled_start,
            actual_start=session.actual_start,
            actual_end=session.actual_end,
            duration_minutes=session.duration_minutes,
            intensity=session.intensity,
            wavelength_nm=session.wavelength_nm,
            frequency_hz=session.frequency_hz,
            completion_percentage=session.completion_percentage,
            user_rating=session.user_rating,
            user_feedback=session.user_feedback,
            cost_paise=session.cost_paise,
            cost_rupees=session.cost_paise / 100 if session.cost_paise else None,
            payment_status=session.payment_status,
            emergency_stop_reason=session.emergency_stop_reason,
            created_at=session.created_at
        )
        for session in sessions
    ]

@router.get("/{session_id}/vitals", response_model=List[VitalReadingResponse])
async def get_session_vitals(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get vital readings for a session"""
    
    # Verify session belongs to user
    result = await db.execute(
        select(Session).where(
            and_(
                Session.id == session_id,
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
    
    # Get vital readings
    result = await db.execute(
        select(VitalReading)
        .where(VitalReading.session_id == session_id)
        .order_by(VitalReading.recorded_at)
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
            recorded_at=vital.recorded_at
        )
        for vital in vitals
    ]

@router.get("/active")
async def get_active_session(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user's currently active session"""
    
    result = await db.execute(
        select(Session).where(
            and_(
                Session.user_id == current_user.id,
                Session.status.in_([SessionStatus.ACTIVE, SessionStatus.PAUSED])
            )
        )
    )
    session = result.scalar_one_or_none()
    
    if not session:
        return {"active_session": None}
    
    return {
        "active_session": {
            "id": str(session.id),
            "status": session.status,
            "session_type": session.session_type,
            "started_at": session.actual_start.isoformat() if session.actual_start else None,
            "duration_minutes": session.duration_minutes,
            "intensity": session.intensity,
            "device_id": session.device_id
        }
    }