"""
API v1 router - combines all endpoint routers
"""

from fastapi import APIRouter
from app.api.v1.endpoints import auth, users, sessions, therapy, vitals, wallet, audit

api_router = APIRouter()

# Include all endpoint routers
api_router.include_router(auth.router, prefix="/auth", tags=["authentication"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(sessions.router, prefix="/sessions", tags=["therapy-sessions"])
api_router.include_router(therapy.router, prefix="/therapy", tags=["therapy-plans"])
api_router.include_router(vitals.router, prefix="/vitals", tags=["vital-monitoring"])
api_router.include_router(wallet.router, prefix="/wallet", tags=["wallet-payments"])
api_router.include_router(audit.router, prefix="/audit", tags=["audit-logging"])