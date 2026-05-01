"""
Wallet and payment models
"""

from datetime import datetime
from enum import Enum
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, JSON, ForeignKey
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base


class TransactionType(str, Enum):
    CREDIT = "credit"  # Money added to wallet
    DEBIT = "debit"   # Money spent from wallet
    REFUND = "refund" # Money refunded
    ADJUSTMENT = "adjustment"  # Admin adjustment


class TransactionStatus(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class PaymentMethod(str, Enum):
    UPI = "upi"
    CARD = "card"
    NET_BANKING = "net_banking"
    WALLET = "wallet"
    PROMOTIONAL = "promotional"


class Wallet(Base):
    __tablename__ = "wallets"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, unique=True, index=True)
    
    # Balance in paise (₹1 = 100 paise)
    balance_paise = Column(Integer, default=0, nullable=False)
    non_refundable_balance_paise = Column(Integer, default=0, nullable=False)
    
    # Limits and restrictions
    daily_spend_limit_paise = Column(Integer, default=1000000)  # ₹10,000 default
    monthly_spend_limit_paise = Column(Integer, default=5000000)  # ₹50,000 default
    
    # Status
    is_active = Column(Boolean, default=True)
    is_frozen = Column(Boolean, default=False)
    freeze_reason = Column(String(255), nullable=True)
    
    # KYC and compliance
    kyc_verified = Column(Boolean, default=False)
    aml_status = Column(String(20), default="clear")  # clear, flagged, under_review
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="wallet")
    transactions = relationship("Transaction", back_populates="wallet")
    
    @property
    def total_balance_paise(self):
        return self.balance_paise + self.non_refundable_balance_paise
    
    @property
    def total_balance_rupees(self):
        return self.total_balance_paise / 100


class Transaction(Base):
    __tablename__ = "transactions"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    wallet_id = Column(String(36), ForeignKey("wallets.id"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    
    # Transaction details
    transaction_type = Column(String(20), nullable=False)
    amount_paise = Column(Integer, nullable=False)
    description = Column(String(255), nullable=False)
    
    # Status and processing
    status = Column(String(20), nullable=False, default=TransactionStatus.PENDING)
    payment_method = Column(String(20), nullable=True)
    
    # External references
    external_transaction_id = Column(String(100), nullable=True, index=True)
    payment_gateway_ref = Column(String(100), nullable=True)
    session_id = Column(String(36), nullable=True)  # If related to a therapy session
    
    # Balance tracking
    balance_before_paise = Column(Integer, nullable=False)
    balance_after_paise = Column(Integer, nullable=False)
    
    # Metadata
    metadata = Column(JSON, nullable=True)  # Additional transaction data
    
    # Audit and compliance
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime, nullable=True)
    
    # Relationships
    wallet = relationship("Wallet", back_populates="transactions")
    user = relationship("User")


class PaymentGatewayLog(Base):
    __tablename__ = "payment_gateway_logs"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    transaction_id = Column(String(36), ForeignKey("transactions.id"), nullable=False, index=True)
    
    # Gateway details
    gateway_name = Column(String(50), nullable=False)  # razorpay, payu, etc.
    gateway_transaction_id = Column(String(100), nullable=False)
    
    # Request/Response data
    request_data = Column(JSON, nullable=True)
    response_data = Column(JSON, nullable=True)
    
    # Status tracking
    gateway_status = Column(String(50), nullable=True)
    error_code = Column(String(20), nullable=True)
    error_message = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    transaction = relationship("Transaction")


class PromoCode(Base):
    __tablename__ = "promo_codes"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Code details
    code = Column(String(20), nullable=False, unique=True, index=True)
    description = Column(String(255), nullable=True)
    
    # Discount details
    discount_type = Column(String(20), nullable=False)  # percentage, fixed_amount
    discount_value = Column(Integer, nullable=False)  # Percentage or paise
    max_discount_paise = Column(Integer, nullable=True)  # Cap for percentage discounts
    
    # Usage limits
    max_uses = Column(Integer, nullable=True)  # Total uses allowed
    max_uses_per_user = Column(Integer, default=1)
    current_uses = Column(Integer, default=0)
    
    # Validity
    valid_from = Column(DateTime, nullable=False)
    valid_until = Column(DateTime, nullable=False)
    is_active = Column(Boolean, default=True)
    
    # Restrictions
    min_transaction_paise = Column(Integer, default=0)
    applicable_therapy_types = Column(JSON, nullable=True)  # List of therapy types
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)