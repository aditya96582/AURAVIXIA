"""
User and authentication models
"""

from datetime import datetime
from enum import Enum
from typing import Optional
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, JSON
from sqlalchemy import String
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base


class UserRole(str, Enum):
    USER = "user"  # Patient
    ADMIN = "admin"
    CLINICAL_SUPERVISOR = "clinical_supervisor"
    SUPPORT = "support"
    AUDITOR = "auditor"


class User(Base):
    __tablename__ = "users"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    role = Column(String(50), nullable=False, default=UserRole.USER)
    
    # Contact information
    email = Column(String(255), unique=True, nullable=True)
    mobile = Column(String(20), unique=True, nullable=True)
    
    # Authentication
    hashed_password = Column(String(255), nullable=False)
    totp_secret = Column(String(32), nullable=True)  # 2FA
    is_2fa_enabled = Column(Boolean, default=False)
    
    # Profile
    first_name = Column(String(100), nullable=True)
    last_name = Column(String(100), nullable=True)
    date_of_birth = Column(DateTime, nullable=True)
    
    # Consent and compliance
    consent_version = Column(String(20), nullable=True)
    kyc_status = Column(String(20), default="pending")  # pending, verified, rejected
    kyc_data = Column(JSON, nullable=True)
    
    # Preferences
    locale = Column(String(10), default="en")
    timezone = Column(String(50), default="Asia/Kolkata")
    accessibility_prefs = Column(JSON, nullable=True)
    
    # Account status
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    last_login = Column(DateTime, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    consents = relationship("Consent", back_populates="user")
    medical_intake = relationship("MedicalIntake", back_populates="user", uselist=False)
    wallet = relationship("Wallet", back_populates="user", uselist=False)
    therapy_plans = relationship("TherapyPlan", back_populates="user")
    sessions = relationship("Session", back_populates="user")
    skin_analyses = relationship("SkinAnalysis", back_populates="user")


class Consent(Base):
    __tablename__ = "consents"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), nullable=False, index=True)
    
    consent_type = Column(String(50), nullable=False)  # data_processing, medical_treatment, etc.
    version = Column(String(20), nullable=False)
    text_hash = Column(String(64), nullable=False)  # SHA-256 of consent text
    
    # Consent capture details
    accepted_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    ip_address = Column(String(45), nullable=True)  # IPv6 support
    user_agent = Column(Text, nullable=True)
    device_info = Column(JSON, nullable=True)
    
    # Digital signature (if applicable)
    signature_data = Column(JSON, nullable=True)
    
    # Audit trail
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="consents")


class MedicalIntake(Base):
    __tablename__ = "medical_intake"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), nullable=False, unique=True, index=True)
    
    # Medical history
    conditions = Column(JSON, nullable=True)  # List of medical conditions
    primary_concern = Column(String(100), nullable=True)
    severity_score = Column(Integer, nullable=True)  # 1-10 scale
    
    # Therapy-specific assessments
    light_sensitivity = Column(Boolean, default=False)
    sound_sensitivity = Column(Boolean, default=False)
    vr_sensitivity = Column(Boolean, default=False)
    
    # Safety screening
    recent_surgery = Column(Boolean, default=False)
    pregnancy_status = Column(Boolean, default=False)
    photosensitive_medications = Column(Boolean, default=False)
    
    # Additional notes (free text - redacted in logs)
    medical_notes = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="medical_intake")