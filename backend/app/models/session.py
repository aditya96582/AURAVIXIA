"""
Therapy session models
"""

from datetime import datetime
from enum import Enum
from typing import Optional
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, JSON, Float, ForeignKey
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base


class SessionStatus(str, Enum):
    SCHEDULED = "scheduled"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    EMERGENCY_STOPPED = "emergency_stopped"


class TherapyType(str, Enum):
    LIGHT_THERAPY = "light_therapy"
    SOUND_THERAPY = "sound_therapy"
    VR_THERAPY = "vr_therapy"
    COMBINED = "combined"


class Session(Base):
    __tablename__ = "sessions"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    therapy_plan_id = Column(String(36), ForeignKey("therapy_plans.id"), nullable=True)
    
    # Session details
    session_type = Column(String(50), nullable=False, default=TherapyType.LIGHT_THERAPY)
    status = Column(String(20), nullable=False, default=SessionStatus.SCHEDULED)
    
    # Timing
    scheduled_start = Column(DateTime, nullable=True)
    actual_start = Column(DateTime, nullable=True)
    actual_end = Column(DateTime, nullable=True)
    duration_minutes = Column(Integer, nullable=True)
    
    # Therapy parameters
    intensity = Column(Float, nullable=True)  # 0.0 to 1.0
    wavelength_nm = Column(Integer, nullable=True)  # For light therapy
    frequency_hz = Column(Float, nullable=True)  # For sound therapy
    
    # Safety and monitoring
    pre_session_vitals = Column(JSON, nullable=True)
    post_session_vitals = Column(JSON, nullable=True)
    vital_alerts = Column(JSON, nullable=True)  # Any alerts during session
    
    # Emergency stop details
    emergency_stop_reason = Column(String(255), nullable=True)
    emergency_stop_time = Column(DateTime, nullable=True)
    emergency_stop_vitals = Column(JSON, nullable=True)
    
    # Session outcome
    completion_percentage = Column(Float, default=0.0)  # 0.0 to 100.0
    user_rating = Column(Integer, nullable=True)  # 1-5 stars
    user_feedback = Column(Text, nullable=True)
    
    # Billing
    cost_paise = Column(Integer, nullable=True)
    payment_status = Column(String(20), default="pending")
    
    # Device information
    device_id = Column(String(100), nullable=True)
    device_firmware = Column(String(50), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="sessions")
    therapy_plan = relationship("TherapyPlan", back_populates="sessions")
    vital_readings = relationship("VitalReading", back_populates="session")


class VitalReading(Base):
    __tablename__ = "vital_readings"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String(36), ForeignKey("sessions.id"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    
    # Vital signs
    heart_rate = Column(Integer, nullable=True)
    spo2 = Column(Float, nullable=True)
    systolic_bp = Column(Integer, nullable=True)
    diastolic_bp = Column(Integer, nullable=True)
    temperature_celsius = Column(Float, nullable=True)
    respiratory_rate = Column(Integer, nullable=True)
    
    # Advanced metrics
    hrv_rmssd = Column(Float, nullable=True)  # Heart rate variability
    gsr_microsiemens = Column(Float, nullable=True)  # Galvanic skin response
    
    # Data quality
    signal_quality = Column(String(20), default="good")  # good, fair, poor
    artifacts_detected = Column(Boolean, default=False)
    
    # Device information
    device_id = Column(String(100), nullable=True)
    sensor_type = Column(String(50), nullable=True)
    
    # Timestamp (high precision for medical data)
    recorded_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationships
    session = relationship("Session", back_populates="vital_readings")
    user = relationship("User")


class TherapyPlan(Base):
    __tablename__ = "therapy_plans"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    
    # Plan details
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    therapy_type = Column(String(50), nullable=False)
    
    # Treatment parameters
    total_sessions = Column(Integer, nullable=False)
    session_duration_minutes = Column(Integer, nullable=False)
    sessions_per_week = Column(Integer, default=3)
    
    # Therapy-specific settings
    intensity_profile = Column(JSON, nullable=True)  # Intensity progression
    wavelength_nm = Column(Integer, nullable=True)
    frequency_hz = Column(Float, nullable=True)
    
    # Clinical information
    indication = Column(String(100), nullable=True)  # What condition this treats
    contraindications = Column(JSON, nullable=True)  # List of contraindications
    expected_outcomes = Column(JSON, nullable=True)
    
    # Approval and oversight
    created_by_clinician_id = Column(String(36), nullable=True)
    approved_by_supervisor_id = Column(String(36), nullable=True)
    approval_date = Column(DateTime, nullable=True)
    
    # Status
    is_active = Column(Boolean, default=True)
    start_date = Column(DateTime, nullable=True)
    end_date = Column(DateTime, nullable=True)
    
    # Pricing
    cost_per_session_paise = Column(Integer, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="therapy_plans")
    sessions = relationship("Session", back_populates="therapy_plan")