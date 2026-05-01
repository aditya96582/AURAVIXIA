"""
Audit and compliance models
"""

from datetime import datetime
from sqlalchemy import Column, String, DateTime, Text, JSON, Index
from sqlalchemy import UUID
import uuid

from app.core.database import Base


class AuditLog(Base):
    """
    Tamper-evident audit log for compliance and security
    """
    __tablename__ = "audit_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Who performed the action
    actor_id = Column(UUID(as_uuid=True), nullable=True, index=True)  # User ID or system
    
    # What action was performed
    action = Column(String(100), nullable=False, index=True)
    
    # What entity was affected
    entity_type = Column(String(50), nullable=False, index=True)
    entity_id = Column(String(255), nullable=False, index=True)
    
    # Why the action was performed (for medical data access)
    purpose_of_use = Column(String(100), nullable=True)
    
    # Additional details (structured data)
    details = Column(JSON, nullable=True)
    
    # Tamper-evident hash chain
    hash_chain_prev = Column(String(64), nullable=True)  # Previous entry hash
    hash_chain_curr = Column(String(64), nullable=False, unique=True)  # Current entry hash
    
    # Timestamp (immutable)
    timestamp = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    
    # Indexes for efficient querying
    __table_args__ = (
        Index('idx_audit_actor_timestamp', 'actor_id', 'timestamp'),
        Index('idx_audit_entity_timestamp', 'entity_type', 'entity_id', 'timestamp'),
        Index('idx_audit_action_timestamp', 'action', 'timestamp'),
    )


class ComplianceEvent(Base):
    """
    High-level compliance events for regulatory reporting
    """
    __tablename__ = "compliance_events"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Event classification
    event_type = Column(String(50), nullable=False, index=True)  # data_breach, system_failure, etc.
    severity = Column(String(20), nullable=False, index=True)  # low, medium, high, critical
    
    # Event details
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    
    # Affected entities
    affected_users = Column(JSON, nullable=True)  # List of affected user IDs
    affected_data_types = Column(JSON, nullable=True)  # Types of data affected
    
    # Response and resolution
    response_actions = Column(JSON, nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    resolution_notes = Column(Text, nullable=True)
    
    # Regulatory reporting
    reported_to_authorities = Column(String(20), default="not_required")  # not_required, pending, completed
    reporting_deadline = Column(DateTime, nullable=True)
    reported_at = Column(DateTime, nullable=True)
    
    # Timestamps
    occurred_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)


class DataRetentionLog(Base):
    """
    Track data retention and deletion for compliance
    """
    __tablename__ = "data_retention_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Data identification
    data_type = Column(String(50), nullable=False, index=True)
    data_id = Column(String(255), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    
    # Retention policy
    retention_policy = Column(String(100), nullable=False)
    retention_period_days = Column(String(20), nullable=False)
    
    # Lifecycle events
    created_at = Column(DateTime, nullable=False)
    scheduled_deletion_at = Column(DateTime, nullable=False, index=True)
    deleted_at = Column(DateTime, nullable=True)
    deletion_method = Column(String(50), nullable=True)  # automatic, manual, user_request
    
    # Compliance notes
    legal_basis = Column(String(100), nullable=True)  # DPDP Act basis for processing
    deletion_reason = Column(String(100), nullable=True)
    
    # Audit trail
    logged_at = Column(DateTime, nullable=False, default=datetime.utcnow)