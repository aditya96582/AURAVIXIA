"""
Authentication endpoints
"""

from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, EmailStr, field_validator
import structlog

from app.core.database import get_db
from app.core.security import (
    verify_password, 
    get_password_hash, 
    create_access_token, 
    create_refresh_token,
    verify_token
)
from app.models.user import User, UserRole
from app.services.auth_service import AuthService
from app.services.audit_service import AuditService

logger = structlog.get_logger()
router = APIRouter()
security = HTTPBearer()

# Pydantic models
class LoginRequest(BaseModel):
    identifier: str  # email or mobile
    password: Optional[str] = None
    otp: Optional[str] = None
    totp_code: Optional[str] = None

class SignupRequest(BaseModel):
    email: Optional[EmailStr] = None
    mobile: Optional[str] = None
    password: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    role: UserRole = UserRole.USER
    
    @field_validator('mobile')
    @classmethod
    def validate_mobile(cls, v):
        if v and not v.startswith('+91'):
            v = '+91' + v.lstrip('+').lstrip('91')
        return v
    
    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters')
        return v

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: dict

class RefreshRequest(BaseModel):
    refresh_token: str


@router.post("/signup", response_model=TokenResponse)
async def signup(
    request: SignupRequest,
    req: Request,
    db: AsyncSession = Depends(get_db)
):
    """
    Register a new user account
    """
    auth_service = AuthService(db)
    audit_service = AuditService(db)
    
    try:
        # Check if user already exists
        existing_user = await auth_service.get_user_by_identifier(
            request.email or request.mobile
        )
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User already exists"
            )
        
        # Create new user
        user_data = {
            "email": request.email,
            "mobile": request.mobile,
            "hashed_password": get_password_hash(request.password),
            "first_name": request.first_name,
            "last_name": request.last_name,
            "role": request.role,
        }
        
        user = await auth_service.create_user(user_data)
        
        # Generate tokens
        access_token = create_access_token({"sub": str(user.id), "role": user.role})
        refresh_token = create_refresh_token({"sub": str(user.id)})
        
        # Log successful signup
        await audit_service.log_auth_event(
            event_type="signup_success",
            user_id=user.id,
            ip_address=req.client.host,
            user_agent=req.headers.get("user-agent")
        )
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=300,  # 5 minutes
            user={
                "id": str(user.id),
                "email": user.email,
                "mobile": user.mobile,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "role": user.role,
                "is_verified": user.is_verified,
                "is_2fa_enabled": user.is_2fa_enabled
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Signup failed", error=str(e))
        await audit_service.log_auth_event(
            event_type="signup_failed",
            identifier=request.email or request.mobile,
            ip_address=req.client.host,
            error=str(e)
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed"
        )


@router.post("/login", response_model=TokenResponse)
async def login(
    request: LoginRequest,
    req: Request,
    db: AsyncSession = Depends(get_db)
):
    """
    Authenticate user and return tokens
    """
    auth_service = AuthService(db)
    audit_service = AuditService(db)
    
    try:
        # Get user by identifier
        user = await auth_service.get_user_by_identifier(request.identifier)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials"
            )
        
        # Verify password or OTP
        if request.password:
            if not verify_password(request.password, user.hashed_password):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid credentials"
                )
        elif request.otp:
            # Verify OTP (implementation depends on OTP service)
            is_valid_otp = await auth_service.verify_otp(user.id, request.otp)
            if not is_valid_otp:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid OTP"
                )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password or OTP required"
            )
        
        # Check 2FA if enabled
        if user.is_2fa_enabled:
            if not request.totp_code:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="2FA code required"
                )
            
            is_valid_totp = await auth_service.verify_totp(user.id, request.totp_code)
            if not is_valid_totp:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid 2FA code"
                )
        
        # Update last login
        await auth_service.update_last_login(user.id)
        
        # Generate tokens
        access_token = create_access_token({"sub": str(user.id), "role": user.role})
        refresh_token = create_refresh_token({"sub": str(user.id)})
        
        # Log successful login
        await audit_service.log_auth_event(
            event_type="login_success",
            user_id=user.id,
            ip_address=req.client.host,
            user_agent=req.headers.get("user-agent")
        )
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=300,  # 5 minutes
            user={
                "id": str(user.id),
                "email": user.email,
                "mobile": user.mobile,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "role": user.role,
                "is_verified": user.is_verified,
                "is_2fa_enabled": user.is_2fa_enabled,
                "locale": user.locale,
                "accessibility_prefs": user.accessibility_prefs
            }
        )
        
    except HTTPException:
        # Log failed login attempt
        await audit_service.log_auth_event(
            event_type="login_failed",
            identifier=request.identifier,
            ip_address=req.client.host,
            user_agent=req.headers.get("user-agent")
        )
        raise
    except Exception as e:
        logger.error("Login failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication failed"
        )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    request: RefreshRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Refresh access token using refresh token
    """
    try:
        # Verify refresh token
        payload = verify_token(request.refresh_token)
        user_id = payload.get("sub")
        
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token"
            )
        
        # Get user
        auth_service = AuthService(db)
        user = await auth_service.get_user_by_id(user_id)
        
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive"
            )
        
        # Generate new tokens
        access_token = create_access_token({"sub": str(user.id), "role": user.role})
        new_refresh_token = create_refresh_token({"sub": str(user.id)})
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=new_refresh_token,
            expires_in=300,
            user={
                "id": str(user.id),
                "email": user.email,
                "mobile": user.mobile,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "role": user.role,
                "is_verified": user.is_verified,
                "is_2fa_enabled": user.is_2fa_enabled
            }
        )
        
    except Exception as e:
        logger.error("Token refresh failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token refresh failed"
        )


@router.post("/logout")
async def logout(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
):
    """
    Logout user and invalidate tokens
    """
    try:
        audit_service = AuditService(db)
        # Verify token and get user
        payload = verify_token(credentials.credentials)
        user_id = payload.get("sub")
        
        if user_id:
            # Log logout event
            await audit_service.log_auth_event(
                event_type="logout",
                user_id=user_id
            )
        
        # In a production system, you'd add the token to a blacklist
        # For now, we just return success
        return {"message": "Logged out successfully"}
        
    except Exception as e:
        logger.error("Logout failed", error=str(e))
        # Don't fail logout even if token is invalid
        return {"message": "Logged out"}


@router.get("/me")
async def get_current_user_info(
    db: AsyncSession = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    """
    Get current user information
    """
    try:
        # Verify token
        payload = verify_token(credentials.credentials)
        user_id = payload.get("sub")
        
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )
        
        # Get user
        auth_service = AuthService(db)
        user = await auth_service.get_user_by_id(user_id)
        
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive"
            )
        
        return {
            "id": str(user.id),
            "email": user.email,
            "mobile": user.mobile,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "role": user.role,
            "is_verified": user.is_verified,
            "is_2fa_enabled": user.is_2fa_enabled,
            "locale": user.locale,
            "accessibility_prefs": user.accessibility_prefs,
            "last_login": user.last_login.isoformat() if user.last_login else None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Get current user failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get user information"
        )