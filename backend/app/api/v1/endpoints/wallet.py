"""
Wallet and payment endpoints
"""

from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from pydantic import BaseModel
import structlog

from app.core.database import get_db
from app.models.user import User
from app.models.wallet import Wallet, Transaction, TransactionType, TransactionStatus, PaymentMethod
from app.api.v1.endpoints.auth import get_current_user

logger = structlog.get_logger()
router = APIRouter()

# Pydantic models
class WalletBalance(BaseModel):
    balance_paise: int
    non_refundable_balance_paise: int
    total_balance_paise: int
    balance_rupees: float
    non_refundable_balance_rupees: float
    total_balance_rupees: float
    is_active: bool
    is_frozen: bool
    kyc_verified: bool

class TransactionCreate(BaseModel):
    amount_paise: int
    description: str
    payment_method: PaymentMethod
    external_transaction_id: Optional[str] = None

class TransactionResponse(BaseModel):
    id: str
    transaction_type: str
    amount_paise: int
    amount_rupees: float
    description: str
    status: str
    payment_method: Optional[str]
    balance_after_paise: int
    balance_after_rupees: float
    created_at: datetime
    processed_at: Optional[datetime]

@router.get("/balance", response_model=WalletBalance)
async def get_wallet_balance(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get current wallet balance"""
    result = await db.execute(
        select(Wallet).where(Wallet.user_id == current_user.id)
    )
    wallet = result.scalar_one_or_none()
    
    if not wallet:
        # Create wallet if it doesn't exist
        wallet = Wallet(
            user_id=current_user.id,
            balance_paise=0,
            non_refundable_balance_paise=0
        )
        db.add(wallet)
        await db.commit()
        await db.refresh(wallet)
    
    return WalletBalance(
        balance_paise=wallet.balance_paise,
        non_refundable_balance_paise=wallet.non_refundable_balance_paise,
        total_balance_paise=wallet.total_balance_paise,
        balance_rupees=wallet.balance_paise / 100,
        non_refundable_balance_rupees=wallet.non_refundable_balance_paise / 100,
        total_balance_rupees=wallet.total_balance_rupees,
        is_active=wallet.is_active,
        is_frozen=wallet.is_frozen,
        kyc_verified=wallet.kyc_verified
    )

@router.get("/transactions", response_model=List[TransactionResponse])
async def get_transaction_history(
    limit: int = 50,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get transaction history"""
    result = await db.execute(
        select(Transaction)
        .where(Transaction.user_id == current_user.id)
        .order_by(desc(Transaction.created_at))
        .limit(limit)
        .offset(offset)
    )
    transactions = result.scalars().all()
    
    return [
        TransactionResponse(
            id=str(txn.id),
            transaction_type=txn.transaction_type,
            amount_paise=txn.amount_paise,
            amount_rupees=txn.amount_paise / 100,
            description=txn.description,
            status=txn.status,
            payment_method=txn.payment_method,
            balance_after_paise=txn.balance_after_paise,
            balance_after_rupees=txn.balance_after_paise / 100,
            created_at=txn.created_at,
            processed_at=txn.processed_at
        )
        for txn in transactions
    ]

@router.post("/recharge")
async def recharge_wallet(
    transaction_data: TransactionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Add money to wallet"""
    if transaction_data.amount_paise <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Amount must be positive"
        )
    
    # Get wallet
    result = await db.execute(
        select(Wallet).where(Wallet.user_id == current_user.id)
    )
    wallet = result.scalar_one_or_none()
    
    if not wallet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Wallet not found"
        )
    
    if wallet.is_frozen:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Wallet is frozen"
        )
    
    # Create transaction
    transaction = Transaction(
        wallet_id=wallet.id,
        user_id=current_user.id,
        transaction_type=TransactionType.CREDIT,
        amount_paise=transaction_data.amount_paise,
        description=transaction_data.description,
        status=TransactionStatus.COMPLETED,  # In real app, would be PENDING initially
        payment_method=transaction_data.payment_method,
        external_transaction_id=transaction_data.external_transaction_id,
        balance_before_paise=wallet.balance_paise,
        balance_after_paise=wallet.balance_paise + transaction_data.amount_paise,
        processed_at=datetime.utcnow()
    )
    
    # Update wallet balance
    wallet.balance_paise += transaction_data.amount_paise
    wallet.updated_at = datetime.utcnow()
    
    db.add(transaction)
    await db.commit()
    await db.refresh(transaction)
    
    logger.info("Wallet recharged", 
                user_id=current_user.id, 
                amount_paise=transaction_data.amount_paise,
                transaction_id=transaction.id)
    
    return {
        "message": "Wallet recharged successfully",
        "transaction_id": str(transaction.id),
        "new_balance_paise": wallet.balance_paise,
        "new_balance_rupees": wallet.balance_paise / 100
    }

@router.post("/debit")
async def debit_wallet(
    amount_paise: int,
    description: str,
    session_id: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Debit money from wallet (for therapy sessions)"""
    if amount_paise <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Amount must be positive"
        )
    
    # Get wallet
    result = await db.execute(
        select(Wallet).where(Wallet.user_id == current_user.id)
    )
    wallet = result.scalar_one_or_none()
    
    if not wallet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Wallet not found"
        )
    
    if wallet.is_frozen:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Wallet is frozen"
        )
    
    if wallet.total_balance_paise < amount_paise:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Insufficient balance"
        )
    
    # Debit from refundable balance first, then non-refundable
    refundable_debit = min(amount_paise, wallet.balance_paise)
    non_refundable_debit = amount_paise - refundable_debit
    
    # Create transaction
    transaction = Transaction(
        wallet_id=wallet.id,
        user_id=current_user.id,
        transaction_type=TransactionType.DEBIT,
        amount_paise=amount_paise,
        description=description,
        status=TransactionStatus.COMPLETED,
        payment_method=PaymentMethod.WALLET,
        session_id=session_id,
        balance_before_paise=wallet.total_balance_paise,
        balance_after_paise=wallet.total_balance_paise - amount_paise,
        processed_at=datetime.utcnow()
    )
    
    # Update wallet balances
    wallet.balance_paise -= refundable_debit
    wallet.non_refundable_balance_paise -= non_refundable_debit
    wallet.updated_at = datetime.utcnow()
    
    db.add(transaction)
    await db.commit()
    await db.refresh(transaction)
    
    logger.info("Wallet debited", 
                user_id=current_user.id, 
                amount_paise=amount_paise,
                transaction_id=transaction.id,
                session_id=session_id)
    
    return {
        "message": "Payment processed successfully",
        "transaction_id": str(transaction.id),
        "new_balance_paise": wallet.total_balance_paise,
        "new_balance_rupees": wallet.total_balance_rupees
    }

@router.get("/spending-summary")
async def get_spending_summary(
    days: int = 30,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get spending summary for the last N days"""
    start_date = datetime.utcnow() - timedelta(days=days)
    
    result = await db.execute(
        select(Transaction)
        .where(
            Transaction.user_id == current_user.id,
            Transaction.transaction_type == TransactionType.DEBIT,
            Transaction.created_at >= start_date,
            Transaction.status == TransactionStatus.COMPLETED
        )
    )
    transactions = result.scalars().all()
    
    total_spent = sum(txn.amount_paise for txn in transactions)
    session_count = len([txn for txn in transactions if txn.session_id])
    
    return {
        "period_days": days,
        "total_spent_paise": total_spent,
        "total_spent_rupees": total_spent / 100,
        "transaction_count": len(transactions),
        "therapy_session_count": session_count,
        "average_per_session_paise": total_spent // session_count if session_count > 0 else 0,
        "average_per_session_rupees": (total_spent / 100) / session_count if session_count > 0 else 0
    }