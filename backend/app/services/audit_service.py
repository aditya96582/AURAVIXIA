"""
Audit service for compliance and security logging
"""

import hashlib
import json
from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

from app.core.database import get_db
from app.models.audit import AuditLog

logger = structlog.get_logger()


class AuditService:
    """
    Service for managing audit logs and compliance tracking
    """
    
    def __init__(self, db: Optional[AsyncSession] = None):
        self.db = db
        self._hash_chain_prev = None
    
    async def log_auth_event(
        self,
        event_type: str,
        user_id: Optional[str] = None,
        identifier: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        error: Optional[str] = None
    ):
        """Log authentication events for security audit"""
        try:
            # Don't log sensitive data in identifier for failed attempts
            safe_identifier = None
            if identifier and event_type.endswith('_success'):
                safe_identifier = self._mask_identifier(identifier)
            
            audit_data = {
                "event_type": event_type,
                "user_id": user_id,
                "identifier": safe_identifier,
                "ip_address": ip_address,
                "user_agent": user_agent,
                "error": error,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            await self._create_audit_log(
                action="auth_event",
                entity_type="authentication",
                entity_id=user_id or "anonymous",
                details=audit_data,
                actor_id=user_id
            )
            
        except Exception as e:
            logger.error("Failed to log auth event", error=str(e))
    
    async def log_api_access(
        self,
        user_id: str,
        endpoint: str,
        method: str,
        status_code: int,
        duration_ms: int,
        request_id: Optional[str] = None
    ):
        """Log API access for audit trail"""
        try:
            audit_data = {
                "endpoint": endpoint,
                "method": method,
                "status_code": status_code,
                "duration_ms": duration_ms,
                "request_id": request_id,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            await self._create_audit_log(
                action="api_access",
                entity_type="api_endpoint",
                entity_id=endpoint,
                details=audit_data,
                actor_id=user_id
            )
            
        except Exception as e:
            logger.error("Failed to log API access", error=str(e))
    
    async def log_session_event(
        self,
        user_id: str,
        session_id: str,
        event_type: str,
        vital_data: Optional[Dict] = None,
        reason: Optional[str] = None
    ):
        """Log therapy session events"""
        try:
            audit_data = {
                "event_type": event_type,
                "session_id": session_id,
                "vital_data": vital_data,
                "reason": reason,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            await self._create_audit_log(
                action="session_event",
                entity_type="therapy_session",
                entity_id=session_id,
                details=audit_data,
                actor_id=user_id
            )
            
        except Exception as e:
            logger.error("Failed to log session event", error=str(e))
    
    async def log_emergency_stop(
        self,
        user_id: str,
        session_id: str,
        reason: str,
        vital_data: Optional[Dict] = None,
        trigger_type: str = "manual"
    ):
        """Log emergency stop events - critical for safety"""
        try:
            audit_data = {
                "event_type": "emergency_stop",
                "session_id": session_id,
                "reason": reason,
                "vital_data": vital_data,
                "trigger_type": trigger_type,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            await self._create_audit_log(
                action="emergency_stop",
                entity_type="safety_event",
                entity_id=session_id,
                details=audit_data,
                actor_id=user_id,
                purpose_of_use="safety_monitoring"
            )
            
            # Also log to structured logger for immediate alerting
            logger.critical(
                "Emergency stop triggered",
                user_id=user_id,
                session_id=session_id,
                reason=reason,
                trigger_type=trigger_type
            )
            
        except Exception as e:
            logger.error("Failed to log emergency stop", error=str(e))
    
    async def log_data_access(
        self,
        user_id: str,
        data_type: str,
        data_id: str,
        action: str,
        purpose_of_use: str
    ):
        """Log access to sensitive medical data"""
        try:
            audit_data = {
                "data_type": data_type,
                "data_id": data_id,
                "action": action,
                "purpose_of_use": purpose_of_use,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            await self._create_audit_log(
                action=f"data_{action}",
                entity_type=data_type,
                entity_id=data_id,
                details=audit_data,
                actor_id=user_id,
                purpose_of_use=purpose_of_use
            )
            
        except Exception as e:
            logger.error("Failed to log data access", error=str(e))
    
    async def _create_audit_log(
        self,
        action: str,
        entity_type: str,
        entity_id: str,
        details: Dict[str, Any],
        actor_id: Optional[str] = None,
        purpose_of_use: Optional[str] = None
    ):
        """Create an audit log entry with hash chain"""
        if not self.db:
            # Get database session if not provided
            async for db in get_db():
                self.db = db
                break
        
        try:
            # Create hash chain for tamper evidence
            details_json = json.dumps(details, sort_keys=True)
            current_hash = hashlib.sha256(
                f"{action}{entity_type}{entity_id}{details_json}{datetime.utcnow().isoformat()}".encode()
            ).hexdigest()
            
            # Chain with previous hash
            if self._hash_chain_prev:
                chain_input = f"{self._hash_chain_prev}{current_hash}"
                chain_hash = hashlib.sha256(chain_input.encode()).hexdigest()
            else:
                chain_hash = current_hash
            
            audit_log = AuditLog(
                actor_id=actor_id,
                action=action,
                entity_type=entity_type,
                entity_id=entity_id,
                purpose_of_use=purpose_of_use,
                details=details,
                hash_chain_prev=self._hash_chain_prev,
                hash_chain_curr=chain_hash
            )
            
            self.db.add(audit_log)
            await self.db.commit()
            
            # Update chain for next entry
            self._hash_chain_prev = chain_hash
            
        except Exception as e:
            logger.error("Failed to create audit log", error=str(e))
            if self.db:
                await self.db.rollback()
    
    def _mask_identifier(self, identifier: str) -> str:
        """Mask sensitive identifiers for logging"""
        if '@' in identifier:  # Email
            parts = identifier.split('@')
            if len(parts[0]) > 2:
                return f"{parts[0][:2]}***@{parts[1]}"
            return f"***@{parts[1]}"
        elif identifier.startswith('+'):  # Phone
            if len(identifier) > 6:
                return f"{identifier[:3]}***{identifier[-2:]}"
            return "***"
        return "***"