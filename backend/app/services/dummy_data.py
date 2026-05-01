"""
Dummy data service for testing and development
"""

import asyncio
from datetime import datetime, timedelta
from typing import List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import random
import uuid

from app.models.user import User, UserRole, Consent, MedicalIntake
from app.models.session import Session, SessionStatus, TherapyType, TherapyPlan, VitalReading
from app.models.wallet import Wallet, Transaction, TransactionType, TransactionStatus, PaymentMethod
from app.core.security import get_password_hash
from app.core.database import AsyncSessionLocal


class DummyDataService:
    """Service to generate realistic dummy data for testing"""
    
    @staticmethod
    async def create_dummy_users(db: AsyncSession, count: int = 10) -> List[User]:
        """Create dummy users with complete profiles"""
        users = []
        
        # Demo user (always create this one)
        demo_user = User(
            id="demo-user-123",
            email="demo@alh.com",
            mobile="+919876543210",
            hashed_password=get_password_hash("demo123"),
            first_name="Demo",
            last_name="User",
            role=UserRole.USER,
            is_active=True,
            is_verified=True,
            is_2fa_enabled=False,
            locale="en",
            timezone="Asia/Kolkata",
            consent_version="1.0",
            kyc_status="verified",
            accessibility_prefs={
                "high_contrast": False,
                "large_text": False,
                "screen_reader": False
            }
        )
        db.add(demo_user)
        users.append(demo_user)
        
        # Additional test users
        first_names = ["Arjun", "Priya", "Rahul", "Sneha", "Vikram", "Anita", "Karan", "Meera", "Sanjay", "Kavya"]
        last_names = ["Sharma", "Patel", "Kumar", "Singh", "Gupta", "Reddy", "Nair", "Joshi", "Mehta", "Agarwal"]
        
        for i in range(min(count - 1, len(first_names))):
            user = User(
                email=f"user{i+1}@alh.com",
                mobile=f"+9198765432{10+i}",
                hashed_password=get_password_hash("password123"),
                first_name=first_names[i],
                last_name=last_names[i],
                role=UserRole.USER,
                is_active=True,
                is_verified=random.choice([True, False]),
                is_2fa_enabled=random.choice([True, False]),
                locale=random.choice(["en", "hi", "ta", "te"]),
                timezone="Asia/Kolkata",
                consent_version="1.0",
                kyc_status=random.choice(["pending", "verified", "rejected"]),
                date_of_birth=datetime.now() - timedelta(days=random.randint(6570, 21900)),  # 18-60 years
                accessibility_prefs={
                    "high_contrast": random.choice([True, False]),
                    "large_text": random.choice([True, False]),
                    "screen_reader": False
                }
            )
            db.add(user)
            users.append(user)
        
        await db.flush()
        return users
    
    @staticmethod
    async def create_dummy_wallets(db: AsyncSession, users: List[User]) -> List[Wallet]:
        """Create wallets for users with random balances"""
        wallets = []
        
        for user in users:
            wallet = Wallet(
                user_id=user.id,
                balance_paise=random.randint(0, 50000),  # ₹0 to ₹500
                non_refundable_balance_paise=random.randint(0, 10000),  # ₹0 to ₹100
                daily_spend_limit_paise=100000,  # ₹1000
                monthly_spend_limit_paise=500000,  # ₹5000
                is_active=True,
                is_frozen=False,
                kyc_verified=user.kyc_status == "verified"
            )
            db.add(wallet)
            wallets.append(wallet)
        
        await db.flush()
        return wallets
    
    @staticmethod
    async def create_dummy_medical_intake(db: AsyncSession, users: List[User]) -> List[MedicalIntake]:
        """Create medical intake records for users"""
        intakes = []
        
        conditions_pool = [
            "Acne", "Eczema", "Psoriasis", "Rosacea", "Melasma", 
            "Age spots", "Fine lines", "Wrinkles", "Hyperpigmentation",
            "Seasonal Affective Disorder", "Anxiety", "Depression"
        ]
        
        for user in users:
            intake = MedicalIntake(
                user_id=user.id,
                conditions=random.sample(conditions_pool, random.randint(0, 3)),
                primary_concern=random.choice(conditions_pool),
                severity_score=random.randint(1, 10),
                light_sensitivity=random.choice([True, False]),
                sound_sensitivity=random.choice([True, False]),
                vr_sensitivity=random.choice([True, False]),
                recent_surgery=random.choice([True, False]),
                pregnancy_status=random.choice([True, False]) if user.first_name in ["Priya", "Sneha", "Anita", "Meera", "Kavya"] else False,
                photosensitive_medications=random.choice([True, False]),
                medical_notes=f"Patient reports {random.choice(['mild', 'moderate', 'severe'])} symptoms. No known allergies."
            )
            db.add(intake)
            intakes.append(intake)
        
        await db.flush()
        return intakes
    
    @staticmethod
    async def create_dummy_therapy_plans(db: AsyncSession, users: List[User]) -> List[TherapyPlan]:
        """Create therapy plans for users"""
        plans = []
        
        plan_templates = [
            {
                "name": "Light Therapy - Basic",
                "description": "Gentle light therapy for skin rejuvenation",
                "therapy_type": TherapyType.LIGHT_THERAPY,
                "total_sessions": 12,
                "session_duration_minutes": 20,
                "sessions_per_week": 3,
                "wavelength_nm": 630,
                "cost_per_session_paise": 2500,
                "indication": "Acne treatment"
            },
            {
                "name": "Light Therapy - Advanced",
                "description": "Intensive light therapy for severe conditions",
                "therapy_type": TherapyType.LIGHT_THERAPY,
                "total_sessions": 20,
                "session_duration_minutes": 30,
                "sessions_per_week": 4,
                "wavelength_nm": 850,
                "cost_per_session_paise": 4000,
                "indication": "Psoriasis treatment"
            },
            {
                "name": "Sound Therapy - Relaxation",
                "description": "Calming sound therapy for stress relief",
                "therapy_type": TherapyType.SOUND_THERAPY,
                "total_sessions": 8,
                "session_duration_minutes": 25,
                "sessions_per_week": 2,
                "frequency_hz": 528.0,
                "cost_per_session_paise": 1500,
                "indication": "Anxiety management"
            }
        ]
        
        for user in users:
            # Create 1-2 plans per user
            for _ in range(random.randint(1, 2)):
                template = random.choice(plan_templates)
                plan = TherapyPlan(
                    user_id=user.id,
                    **template,
                    intensity_profile={
                        "week_1": 0.3,
                        "week_2": 0.5,
                        "week_3": 0.7,
                        "week_4": 0.8
                    },
                    contraindications=["Pregnancy", "Photosensitive medications"],
                    expected_outcomes=["Improved skin texture", "Reduced inflammation", "Better mood"],
                    is_active=True,
                    start_date=datetime.now() - timedelta(days=random.randint(0, 30))
                )
                db.add(plan)
                plans.append(plan)
        
        await db.flush()
        return plans
    
    @staticmethod
    async def create_dummy_sessions(db: AsyncSession, users: List[User], therapy_plans: List[TherapyPlan]) -> List[Session]:
        """Create therapy sessions with realistic data"""
        sessions = []
        
        for user in users:
            user_plans = [p for p in therapy_plans if p.user_id == user.id]
            
            for plan in user_plans:
                # Create 3-8 sessions per plan
                session_count = random.randint(3, 8)
                
                for i in range(session_count):
                    session_start = datetime.now() - timedelta(days=random.randint(1, 30))
                    session_end = session_start + timedelta(minutes=plan.session_duration_minutes)
                    
                    session = Session(
                        user_id=user.id,
                        therapy_plan_id=plan.id,
                        session_type=plan.therapy_type,
                        status=random.choice([SessionStatus.COMPLETED, SessionStatus.COMPLETED, SessionStatus.CANCELLED]),
                        scheduled_start=session_start,
                        actual_start=session_start + timedelta(minutes=random.randint(-5, 15)),
                        actual_end=session_end,
                        duration_minutes=plan.session_duration_minutes + random.randint(-5, 5),
                        intensity=random.uniform(0.3, 0.9),
                        wavelength_nm=plan.wavelength_nm,
                        frequency_hz=plan.frequency_hz,
                        pre_session_vitals={
                            "heart_rate": random.randint(60, 100),
                            "spo2": random.randint(95, 100),
                            "systolic_bp": random.randint(110, 140),
                            "diastolic_bp": random.randint(70, 90)
                        },
                        post_session_vitals={
                            "heart_rate": random.randint(65, 105),
                            "spo2": random.randint(95, 100),
                            "systolic_bp": random.randint(105, 135),
                            "diastolic_bp": random.randint(65, 85)
                        },
                        completion_percentage=random.uniform(85.0, 100.0),
                        user_rating=random.randint(3, 5),
                        user_feedback=random.choice([
                            "Great session, felt very relaxed",
                            "Noticed improvement in skin texture",
                            "Very comfortable experience",
                            "Slight improvement in mood"
                        ]),
                        cost_paise=plan.cost_per_session_paise,
                        payment_status="completed",
                        device_id=f"ALH-DEVICE-{random.randint(1000, 9999)}",
                        device_firmware="v2.1.3"
                    )
                    db.add(session)
                    sessions.append(session)
        
        await db.flush()
        return sessions
    
    @staticmethod
    async def create_dummy_vital_readings(db: AsyncSession, sessions: List[Session]) -> List[VitalReading]:
        """Create vital readings for sessions"""
        readings = []
        
        for session in sessions:
            if session.status != SessionStatus.COMPLETED:
                continue
            
            # Create 5-15 readings per session
            reading_count = random.randint(5, 15)
            session_duration = session.duration_minutes or 20
            
            for i in range(reading_count):
                reading_time = session.actual_start + timedelta(
                    minutes=i * (session_duration / reading_count)
                )
                
                # Simulate realistic vital signs with some variation
                base_hr = 75 + random.randint(-15, 15)
                base_spo2 = 98 + random.randint(-3, 2)
                base_systolic = 120 + random.randint(-20, 20)
                base_diastolic = 80 + random.randint(-15, 15)
                
                reading = VitalReading(
                    session_id=session.id,
                    user_id=session.user_id,
                    heart_rate=max(50, min(150, base_hr + random.randint(-5, 5))),
                    spo2=max(90, min(100, base_spo2 + random.randint(-2, 2))),
                    systolic_bp=max(90, min(180, base_systolic + random.randint(-10, 10))),
                    diastolic_bp=max(60, min(110, base_diastolic + random.randint(-8, 8))),
                    temperature_celsius=36.5 + random.uniform(-0.5, 0.8),
                    respiratory_rate=random.randint(12, 20),
                    hrv_rmssd=random.uniform(20.0, 60.0),
                    gsr_microsiemens=random.uniform(1.0, 10.0),
                    signal_quality=random.choice(["good", "good", "good", "fair", "poor"]),
                    artifacts_detected=random.choice([False, False, False, True]),
                    device_id=session.device_id,
                    sensor_type="PPG+ECG",
                    recorded_at=reading_time
                )
                db.add(reading)
                readings.append(reading)
        
        await db.flush()
        return readings
    
    @staticmethod
    async def create_dummy_transactions(db: AsyncSession, wallets: List[Wallet]) -> List[Transaction]:
        """Create transaction history for wallets"""
        transactions = []
        
        for wallet in wallets:
            # Create 5-15 transactions per wallet
            transaction_count = random.randint(5, 15)
            current_balance = 0
            
            for i in range(transaction_count):
                transaction_date = datetime.now() - timedelta(days=random.randint(1, 90))
                
                if i < 3:  # First few are credits (wallet recharge)
                    transaction_type = TransactionType.CREDIT
                    amount = random.randint(10000, 50000)  # ₹100 to ₹500
                    description = f"Wallet recharge via {random.choice(['UPI', 'Card', 'Net Banking'])}"
                    payment_method = random.choice([PaymentMethod.UPI, PaymentMethod.CARD, PaymentMethod.NET_BANKING])
                else:  # Rest are debits (therapy sessions)
                    transaction_type = TransactionType.DEBIT
                    amount = random.randint(1500, 4000)  # ₹15 to ₹40
                    description = "Light therapy session payment"
                    payment_method = PaymentMethod.WALLET
                
                balance_before = current_balance
                if transaction_type == TransactionType.CREDIT:
                    current_balance += amount
                else:
                    current_balance = max(0, current_balance - amount)
                
                transaction = Transaction(
                    wallet_id=wallet.id,
                    user_id=wallet.user_id,
                    transaction_type=transaction_type,
                    amount_paise=amount,
                    description=description,
                    status=TransactionStatus.COMPLETED,
                    payment_method=payment_method,
                    external_transaction_id=f"TXN{random.randint(100000, 999999)}",
                    balance_before_paise=balance_before,
                    balance_after_paise=current_balance,
                    metadata={
                        "gateway": random.choice(["razorpay", "payu", "cashfree"]),
                        "reference": f"REF{random.randint(10000, 99999)}"
                    },
                    created_at=transaction_date,
                    processed_at=transaction_date + timedelta(seconds=random.randint(1, 300))
                )
                db.add(transaction)
                transactions.append(transaction)
            
            # Update wallet balance
            wallet.balance_paise = current_balance
            wallet.non_refundable_balance_paise = random.randint(0, current_balance // 4)
        
        await db.flush()
        return transactions
    
    @staticmethod
    async def populate_all_dummy_data(db: AsyncSession):
        """Populate all dummy data in correct order"""
        print("Creating dummy users...")
        users = await DummyDataService.create_dummy_users(db, 10)
        
        print("Creating wallets...")
        wallets = await DummyDataService.create_dummy_wallets(db, users)
        
        print("Creating medical intake records...")
        intakes = await DummyDataService.create_dummy_medical_intake(db, users)
        
        print("Creating therapy plans...")
        therapy_plans = await DummyDataService.create_dummy_therapy_plans(db, users)
        
        print("Creating therapy sessions...")
        sessions = await DummyDataService.create_dummy_sessions(db, users, therapy_plans)
        
        print("Creating vital readings...")
        vital_readings = await DummyDataService.create_dummy_vital_readings(db, sessions)
        
        print("Creating transactions...")
        transactions = await DummyDataService.create_dummy_transactions(db, wallets)
        
        await db.commit()
        
        print(f"Created {len(users)} users")
        print(f"Created {len(wallets)} wallets")
        print(f"Created {len(intakes)} medical intake records")
        print(f"Created {len(therapy_plans)} therapy plans")
        print(f"Created {len(sessions)} therapy sessions")
        print(f"Created {len(vital_readings)} vital readings")
        print(f"Created {len(transactions)} transactions")
        
        return {
            "users": users,
            "wallets": wallets,
            "intakes": intakes,
            "therapy_plans": therapy_plans,
            "sessions": sessions,
            "vital_readings": vital_readings,
            "transactions": transactions
        }


async def init_dummy_data():
    """Initialize dummy data - run this once"""
    async with AsyncSessionLocal() as db:
        await DummyDataService.populate_all_dummy_data(db)


if __name__ == "__main__":
    asyncio.run(init_dummy_data())