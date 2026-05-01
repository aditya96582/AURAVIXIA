"""
Vital monitoring service
"""

import asyncio
import json
from typing import Dict, Set
from datetime import datetime
import structlog

logger = structlog.get_logger()


class VitalMonitorService:
    def __init__(self):
        self.active_sessions: Set[str] = set()
        self.websocket_connections: Dict[str, any] = {}
        self.running = False

    async def start(self):
        """Start the vital monitoring service"""
        self.running = True
        logger.info("Vital monitoring service started")

    async def stop(self):
        """Stop the vital monitoring service"""
        self.running = False
        # Close all websocket connections
        for ws in self.websocket_connections.values():
            try:
                await ws.close()
            except:
                pass
        self.websocket_connections.clear()
        self.active_sessions.clear()
        logger.info("Vital monitoring service stopped")

    async def add_session(self, session_id: str, websocket):
        """Add a new monitoring session"""
        self.active_sessions.add(session_id)
        self.websocket_connections[session_id] = websocket
        logger.info("Added vital monitoring session", session_id=session_id)

    async def remove_session(self, session_id: str):
        """Remove a monitoring session"""
        self.active_sessions.discard(session_id)
        if session_id in self.websocket_connections:
            del self.websocket_connections[session_id]
        logger.info("Removed vital monitoring session", session_id=session_id)

    async def broadcast_vital_data(self, session_id: str, vital_data: dict):
        """Broadcast vital data to connected clients"""
        if session_id in self.websocket_connections:
            ws = self.websocket_connections[session_id]
            try:
                message = {
                    "type": "vital_data",
                    "session_id": session_id,
                    "vitals": vital_data,
                    "timestamp": datetime.utcnow().isoformat()
                }
                await ws.send_text(json.dumps(message))
            except Exception as e:
                logger.error("Failed to send vital data", error=str(e), session_id=session_id)
                await self.remove_session(session_id)

    async def emergency_stop_session(self, session_id: str, reason: str):
        """Trigger emergency stop for a session"""
        if session_id in self.websocket_connections:
            ws = self.websocket_connections[session_id]
            try:
                message = {
                    "type": "emergency_stop",
                    "session_id": session_id,
                    "reason": reason,
                    "timestamp": datetime.utcnow().isoformat()
                }
                await ws.send_text(json.dumps(message))
                logger.critical("Emergency stop triggered", session_id=session_id, reason=reason)
            except Exception as e:
                logger.error("Failed to send emergency stop", error=str(e), session_id=session_id)