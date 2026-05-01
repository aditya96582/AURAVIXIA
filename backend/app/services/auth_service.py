"""
Authentication service with comprehensive user management
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload
import secrets
import pyotp
import qrcode
from io import BytesIO
import base64

from app.models.user import User, UserRole, Consent, MedicalIntake
from app.models.wallet import Wallet
from app.core.security import verify_password, get_password_hash, generate_otp
from app.core.config import settings


class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_user_by_id(self, user_id: str) -> Optional[User]:
        """Get user by ID"""
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        return result.scalar_one_or_none()
    
    async def get_user_by_identifier(self, identifier: str) -> Optional[User]:
        """Get user by email or mobile"""
        result = await self.db.execute(
            select(User).where(
                (User.email == identifier) | (User.mobile == identifier)
            )
        )
        return result.scalar_one_or_none()
    
    async def create_user(self, user_data: Dict[str, Any]) -> User:
        """Create new user with wallet and basic setup"""
        # Create user
        user = User(**user_data)
        self.db.add(user)
        await self.db.flush()  # Get user ID
        
        # Create wallet
        wallet = Wallet(
            user_id=user.id,
            balance_paise=0,
            non_refundable_balance_paise=0
        )
        self.db.add(wallet)
        
        # Create medical intake record
        medical_intake = MedicalIntake(
            user_id=user.id,
            conditions=[],
            light_sensitivity=False,
            sound_sensitivity=False,
            vr_sensitivity=False
        )
        self.db.add(medical_intake)
        
        await self.db.commit()
        await self.db.refresh(user)
        return user
    
    async def authenticate_user(self, identifier: str, password: str) -> Optional[User]:
        """Authenticate user with password"""
        user = await self.get_user_by_identifier(identifier)
        if not user:
            return None
        
        if not user.is_active:
            return None
        
        if user.is_locked:
            return None
        
        if not verify_password(password, user.hashed_password):
            # Increment failed attempts
            await self.increment_failed_attempts(user.id)
            return None
        
        # Reset failed attempts on successful login
        await self.reset_failed_attempts(user.id)
        return user
    
    async def increment_failed_attempts(self, user_id: str):
        """Increment failed login attempts and lock if necessary"""
        await self.db.execute(
            update(User)
            .where(User.id == user_id)
            .values(failed_login_attempts=User.failed_login_attempts + 1)
        )
        
        # Check if user should be locked (5 failed attempts)
        user = await self.get_user_by_id(user_id)
        if user and user.failed_login_attempts >= 5:
            lock_until = datetime.utcnow() + timedelta(minutes=30)
            await self.db.execute(
                update(User)
                .where(User.id == user_id)
                .values(locked_until=lock_until)
            )
        
        await self.db.commit()
    
    async def reset_failed_attempts(self, user_id: str):
        """Reset failed login attempts"""
        await self.db.execute(
            update(User)
            .where(User.id == user_id)
            .values(
                failed_login_attempts=0,
                locked_until=None
            )
        )
        await self.db.commit()
    
    async def update_last_login(self, user_id: str):
        """Update user's last login timestamp"""
        await self.db.execute(
            update(User)
            .where(User.id == user_id)
            .values(last_login=datetime.utcnow())
        )
        await self.db.commit()
    
    async def setup_2fa(self, user_id: str) -> Dict[str, str]:
        """Setup 2FA for user and return QR code"""
        user = await self.get_user_by_id(user_id)
        if not user:
            raise ValueError("User not found")
        
        # Generate TOTP secret
        secret = pyotp.random_base32()
        
        # Create TOTP URI
        totp_uri = pyotp.totp.TOTP(secret).provisioning_uri(
            name=user.email or user.mobile,
            issuer_name="ALH Medical"
        )
        
        # Generate QR code
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(totp_uri)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        qr_code_base64 = base64.b64encode(buffer.getvalue()).decode()
        
        # Save secret (not enabled yet)
        await self.db.execute(
            update(User)
            .where(User.id == user_id)
            .values(totp_secret=secret)
        )
        await self.db.commit()
        
        return {
            "secret": secret,
            "qr_code": f"data:image/png;base64,{qr_code_base64}",
            "manual_entry_key": secret
        }
    
    async def verify_totp(self, user_id: str, totp_code: str) -> bool:
        """Verify TOTP code"""
        user = await self.get_user_by_id(user_id)
        if not user or not user.totp_secret:
            return False
        
        totp = pyotp.TOTP(user.totp_secret)
        return totp.verify(totp_code, valid_window=1)
    
    async def enable_2fa(self, user_id: str, totp_code: str) -> bool:
        """Enable 2FA after verifying TOTP code"""
        if await self.verify_totp(user_id, totp_code):
            await self.db.execute(
                update(User)
                .where(User.id == user_id)
                .values(is_2fa_enabled=True)
            )
            await self.db.commit()
            return True
        return False
    
    async def disable_2fa(self, user_id: str, password: str) -> bool:
        """Disable 2FA after password verification"""
        user = await self.get_user_by_id(user_id)
        if not user or not verify_password(password, user.hashed_password):
            return False
        
        await self.db.execute(
            update(User)
            .where(User.id == user_id)
            .values(
                is_2fa_enabled=False,
                totp_secret=None
            )
        )
        await self.db.commit()
        return True
    
    async def send_otp(self, identifier: str) -> bool:
        """Send OTP for passwordless login (mock implementation)"""
        user = await self.get_user_by_identifier(identifier)
        if not user:
            return False
        
        otp = generate_otp()
        # In production, send via SMS/email
        # For now, just log it
        print(f"OTP for {identifier}: {otp}")
        
        # Store OTP with expiry (in production, use Redis)
        # For now, we'll skip OTP verification in mock
        return True
    
    async def verify_otp(self, user_id: str, otp: str) -> bool:
        """Verify OTP (mock implementation)"""
        # In production, verify against stored OTP
        # For mock, accept any 6-digit number
        return len(otp) == 6 and otp.isdigit()
    
    async def record_consent(self, user_id: str, consent_data: Dict[str, Any]) -> Consent:
        """Record user consent"""
        consent = Consent(
            user_id=user_id,
            consent_type=consent_data["consent_type"],
            version=consent_data["version"],
            text_hash=consent_data["text_hash"],
            ip_address=consent_data.get("ip_address"),
            user_agent=consent_data.get("user_agent"),
            device_info=consent_data.get("device_info"),
            signature_data=consent_data.get("signature_data")
        )
        
        self.db.add(consent)
        await self.db.commit()
        await self.db.refresh(consent)
        return consent
    
    async def get_user_consents(self, user_id: str) -> List[Consent]:
        """Get all consents for user"""
        result = await self.db.execute(
            select(Consent)
            .where(Consent.user_id == user_id)
            .order_by(Consent.created_at.desc())
        )
        return result.scalars().all()
    
    async def update_medical_intake(self, user_id: str, intake_data: Dict[str, Any]) -> MedicalIntake:
        """Update medical intake information"""
        # Get existing intake
        result = await self.db.execute(
            select(MedicalIntake).where(MedicalIntake.user_id == user_id)
        )
        intake = result.scalar_one_or_none()
        
        if not intake:
            intake = MedicalIntake(user_id=user_id)
            self.db.add(intake)
        
        # Update fields
        for field, value in intake_data.items():
            if hasattr(intake, field):
                setattr(intake, field, value)
        
        intake.updated_at = datetime.utcnow()
        
        await self.db.commit()
        await self.db.refresh(intake)
        return intake
    
    async def get_medical_intake(self, user_id: str) -> Optional[MedicalIntake]:
        """Get medical intake for user"""
        result = await self.db.execute(
            select(MedicalIntake).where(MedicalIntake.user_id == user_id)
        )
        return result.scalar_one_or_none()