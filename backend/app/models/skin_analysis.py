"""
Skin analysis models
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Text, JSON, Float
from sqlalchemy import String
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base


class SkinAnalysis(Base):
    __tablename__ = "skin_analyses"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), nullable=False, index=True)
    
    # Image reference (not stored directly for privacy)
    image_hash = Column(String(64), nullable=False)  # SHA-256 of image
    image_metadata = Column(JSON, nullable=True)  # Size, format, etc.
    
    # Analysis results
    preprocessing_meta = Column(JSON, nullable=True)  # Quality checks, etc.
    findings = Column(JSON, nullable=False)  # Structured analysis results
    confidence_score = Column(Float, nullable=False)  # 0.0 to 1.0
    
    # Recommendations
    recommended_plan_id = Column(String(36), nullable=True)
    contraindications = Column(JSON, nullable=True)
    
    # Analysis metadata
    model_version = Column(String(50), nullable=False)
    processing_time_ms = Column(Integer, nullable=True)
    
    # Privacy and consent
    consent_given = Column(String(20), default="local_only")  # local_only, server_analysis
    data_retention_days = Column(Integer, default=30)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=True)  # Auto-deletion date
    
    # Relationships
    user = relationship("User", back_populates="skin_analyses")