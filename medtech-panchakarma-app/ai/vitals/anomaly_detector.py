"""
AyurSutra Care - Vitals Anomaly Detection Service
Real-time anomaly detection for vitals monitoring
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any
import logging
import numpy as np
from datetime import datetime, timedelta
import asyncio
import json
from collections import deque
import statistics

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="AyurSutra Vitals Anomaly Detector",
    description="Real-time vitals anomaly detection and alerting",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic models
class VitalsReading(BaseModel):
    user_id: str
    timestamp: datetime
    heart_rate: int = Field(..., ge=30, le=220)
    spo2: int = Field(..., ge=70, le=100)
    ecg_value: float = Field(..., ge=-5.0, le=5.0)
    device_id: Optional[str] = None

class AnomalyAlert(BaseModel):
    user_id: str
    alert_type: str
    severity: str  # low, medium, high, critical
    message: str
    vitals_reading: VitalsReading
    confidence: float = Field(..., ge=0.0, le=1.0)
    timestamp: datetime
    recommendations: List[str] = []

class ThresholdConfig(BaseModel):
    user_id: str
    heart_rate_min: int = 60
    heart_rate_max: int = 100
    spo2_min: int = 95
    ecg_threshold: float = 2.0
    custom_thresholds: Optional[Dict[str, Any]] = None

class AnomalyDetectionResponse(BaseModel):
    user_id: str
    is_anomaly: bool
    anomalies: List[AnomalyAlert]
    risk_score: float = Field(..., ge=0.0, le=1.0)
    processed_at: datetime

# Normal ranges and thresholds
DEFAULT_THRESHOLDS = {
    "heart_rate": {"min": 60, "max": 100, "critical_min": 40, "critical_max": 150},
    "spo2": {"min": 95, "critical_min": 90},
    "ecg": {"threshold": 2.0, "critical_threshold": 3.0},
    "variability": {"hr_max_change": 30, "spo2_max_change": 5}
}

class VitalsBuffer:
    """Circular buffer for storing recent vitals readings"""
    
    def __init__(self, max_size: int = 100):
        self.max_size = max_size
        self.readings = deque(maxlen=max_size)
        self.user_buffers = {}
    
    def add_reading(self, user_id: str, reading: VitalsReading):
        if user_id not in self.user_buffers:
            self.user_buffers[user_id] = deque(maxlen=self.max_size)
        
        self.user_buffers[user_id].append(reading)
    
    def get_recent_readings(self, user_id: str, count: int = 10) -> List[VitalsReading]:
        if user_id not in self.user_buffers:
            return []
        
        buffer = self.user_buffers[user_id]
        return list(buffer)[-count:] if len(buffer) >= count else list(buffer)
    
    def get_statistics(self, user_id: str, minutes: int = 5) -> Dict[str, float]:
        """Get statistical summary of recent readings"""
        if user_id not in self.user_buffers:
            return {}
        
        cutoff_time = datetime.now() - timedelta(minutes=minutes)
        recent_readings = [
            r for r in self.user_buffers[user_id] 
            if r.timestamp >= cutoff_time
        ]
        
        if not recent_readings:
            return {}
        
        hr_values = [r.heart_rate for r in recent_readings]
        spo2_values = [r.spo2 for r in recent_readings]
        ecg_values = [r.ecg_value for r in recent_readings]
        
        return {
            "hr_mean": statistics.mean(hr_values),
            "hr_std": statistics.stdev(hr_values) if len(hr_values) > 1 else 0,
            "hr_min": min(hr_values),
            "hr_max": max(hr_values),
            "spo2_mean": statistics.mean(spo2_values),
            "spo2_std": statistics.stdev(spo2_values) if len(spo2_values) > 1 else 0,
            "spo2_min": min(spo2_values),
            "ecg_mean": statistics.mean(ecg_values),
            "ecg_std": statistics.stdev(ecg_values) if len(ecg_values) > 1 else 0,
            "reading_count": len(recent_readings)
        }

class AnomalyDetector:
    """Main anomaly detection engine"""
    
    def __init__(self):
        self.vitals_buffer = VitalsBuffer()
        self.user_thresholds = {}
        self.alert_history = {}
        
    def set_user_thresholds(self, config: ThresholdConfig):
        """Set custom thresholds for a user"""
        self.user_thresholds[config.user_id] = {
            "heart_rate_min": config.heart_rate_min,
            "heart_rate_max": config.heart_rate_max,
            "spo2_min": config.spo2_min,
            "ecg_threshold": config.ecg_threshold,
            "custom": config.custom_thresholds or {}
        }
    
    def get_user_thresholds(self, user_id: str) -> Dict[str, Any]:
        """Get thresholds for a user (custom or default)"""
        if user_id in self.user_thresholds:
            return self.user_thresholds[user_id]
        return DEFAULT_THRESHOLDS
    
    def detect_anomalies(self, reading: VitalsReading) -> AnomalyDetectionResponse:
        """Main anomaly detection method"""
        # Add reading to buffer
        self.vitals_buffer.add_reading(reading.user_id, reading)
        
        anomalies = []
        risk_score = 0.0
        
        # Get user thresholds
        thresholds = self.get_user_thresholds(reading.user_id)
        
        # 1. Threshold-based detection
        threshold_anomalies = self._detect_threshold_anomalies(reading, thresholds)
        anomalies.extend(threshold_anomalies)
        
        # 2. Trend-based detection
        trend_anomalies = self._detect_trend_anomalies(reading)
        anomalies.extend(trend_anomalies)
        
        # 3. Pattern-based detection
        pattern_anomalies = self._detect_pattern_anomalies(reading)
        anomalies.extend(pattern_anomalies)
        
        # Calculate overall risk score
        if anomalies:
            risk_score = max(anomaly.confidence for anomaly in anomalies)
            risk_score = min(1.0, risk_score * 1.2)  # Boost risk if multiple anomalies
        
        # Store alert history
        if anomalies:
            if reading.user_id not in self.alert_history:
                self.alert_history[reading.user_id] = []
            self.alert_history[reading.user_id].extend(anomalies)
        
        return AnomalyDetectionResponse(
            user_id=reading.user_id,
            is_anomaly=len(anomalies) > 0,
            anomalies=anomalies,
            risk_score=risk_score,
            processed_at=datetime.now()
        )
    
    def _detect_threshold_anomalies(self, reading: VitalsReading, 
                                   thresholds: Dict[str, Any]) -> List[AnomalyAlert]:
        """Detect anomalies based on threshold violations"""
        anomalies = []
        
        # Heart rate anomalies
        if reading.heart_rate < thresholds.get("heart_rate", {}).get("critical_min", 40):
            anomalies.append(AnomalyAlert(
                user_id=reading.user_id,
                alert_type="bradycardia",
                severity="critical",
                message=f"Critical bradycardia detected: {reading.heart_rate} BPM",
                vitals_reading=reading,
                confidence=0.95,
                timestamp=datetime.now(),
                recommendations=["Seek immediate medical attention", "Check device placement"]
            ))
        elif reading.heart_rate < thresholds.get("heart_rate_min", 60):
            anomalies.append(AnomalyAlert(
                user_id=reading.user_id,
                alert_type="low_heart_rate",
                severity="medium",
                message=f"Low heart rate detected: {reading.heart_rate} BPM",
                vitals_reading=reading,
                confidence=0.8,
                timestamp=datetime.now(),
                recommendations=["Monitor closely", "Consider rest"]
            ))
        
        if reading.heart_rate > thresholds.get("heart_rate", {}).get("critical_max", 150):
            anomalies.append(AnomalyAlert(
                user_id=reading.user_id,
                alert_type="tachycardia",
                severity="critical",
                message=f"Critical tachycardia detected: {reading.heart_rate} BPM",
                vitals_reading=reading,
                confidence=0.95,
                timestamp=datetime.now(),
                recommendations=["Seek immediate medical attention", "Stop current activity"]
            ))
        elif reading.heart_rate > thresholds.get("heart_rate_max", 100):
            anomalies.append(AnomalyAlert(
                user_id=reading.user_id,
                alert_type="high_heart_rate",
                severity="medium",
                message=f"Elevated heart rate detected: {reading.heart_rate} BPM",
                vitals_reading=reading,
                confidence=0.8,
                timestamp=datetime.now(),
                recommendations=["Take deep breaths", "Consider reducing activity intensity"]
            ))
        
        # SpO2 anomalies
        if reading.spo2 < thresholds.get("spo2", {}).get("critical_min", 90):
            anomalies.append(AnomalyAlert(
                user_id=reading.user_id,
                alert_type="hypoxemia",
                severity="critical",
                message=f"Critical oxygen saturation: {reading.spo2}%",
                vitals_reading=reading,
                confidence=0.9,
                timestamp=datetime.now(),
                recommendations=["Seek immediate medical attention", "Ensure proper breathing"]
            ))
        elif reading.spo2 < thresholds.get("spo2_min", 95):
            anomalies.append(AnomalyAlert(
                user_id=reading.user_id,
                alert_type="low_spo2",
                severity="medium",
                message=f"Low oxygen saturation: {reading.spo2}%",
                vitals_reading=reading,
                confidence=0.75,
                timestamp=datetime.now(),
                recommendations=["Check sensor placement", "Take deep breaths"]
            ))
        
        # ECG anomalies
        if abs(reading.ecg_value) > thresholds.get("ecg", {}).get("critical_threshold", 3.0):
            anomalies.append(AnomalyAlert(
                user_id=reading.user_id,
                alert_type="ecg_abnormal",
                severity="high",
                message=f"Abnormal ECG reading detected: {reading.ecg_value:.2f}",
                vitals_reading=reading,
                confidence=0.85,
                timestamp=datetime.now(),
                recommendations=["Consult healthcare provider", "Avoid strenuous activity"]
            ))
        
        return anomalies
    
    def _detect_trend_anomalies(self, reading: VitalsReading) -> List[AnomalyAlert]:
        """Detect anomalies based on trends in recent readings"""
        anomalies = []
        recent_readings = self.vitals_buffer.get_recent_readings(reading.user_id, 10)
        
        if len(recent_readings) < 5:
            return anomalies  # Need more data for trend analysis
        
        # Calculate trends
        hr_values = [r.heart_rate for r in recent_readings[-5:]]
        spo2_values = [r.spo2 for r in recent_readings[-5:]]
        
        # Heart rate trend
        hr_trend = np.polyfit(range(len(hr_values)), hr_values, 1)[0]
        if hr_trend > 5:  # Increasing by more than 5 BPM per reading
            anomalies.append(AnomalyAlert(
                user_id=reading.user_id,
                alert_type="hr_increasing_trend",
                severity="medium",
                message="Rapidly increasing heart rate trend detected",
                vitals_reading=reading,
                confidence=0.7,
                timestamp=datetime.now(),
                recommendations=["Monitor closely", "Consider rest"]
            ))
        elif hr_trend < -5:  # Decreasing by more than 5 BPM per reading
            anomalies.append(AnomalyAlert(
                user_id=reading.user_id,
                alert_type="hr_decreasing_trend",
                severity="medium",
                message="Rapidly decreasing heart rate trend detected",
                vitals_reading=reading,
                confidence=0.7,
                timestamp=datetime.now(),
                recommendations=["Monitor closely", "Check device connection"]
            ))
        
        # SpO2 trend
        spo2_trend = np.polyfit(range(len(spo2_values)), spo2_values, 1)[0]
        if spo2_trend < -1:  # Decreasing by more than 1% per reading
            anomalies.append(AnomalyAlert(
                user_id=reading.user_id,
                alert_type="spo2_decreasing_trend",
                severity="high",
                message="Decreasing oxygen saturation trend detected",
                vitals_reading=reading,
                confidence=0.8,
                timestamp=datetime.now(),
                recommendations=["Check breathing", "Ensure proper sensor placement"]
            ))
        
        return anomalies
    
    def _detect_pattern_anomalies(self, reading: VitalsReading) -> List[AnomalyAlert]:
        """Detect anomalies based on patterns and variability"""
        anomalies = []
        stats = self.vitals_buffer.get_statistics(reading.user_id, minutes=2)
        
        if not stats or stats.get("reading_count", 0) < 10:
            return anomalies
        
        # High heart rate variability
        if stats.get("hr_std", 0) > 20:
            anomalies.append(AnomalyAlert(
                user_id=reading.user_id,
                alert_type="high_hr_variability",
                severity="medium",
                message=f"High heart rate variability detected (std: {stats['hr_std']:.1f})",
                vitals_reading=reading,
                confidence=0.6,
                timestamp=datetime.now(),
                recommendations=["Practice relaxation techniques", "Check for movement artifacts"]
            ))
        
        # Sudden changes
        if len(self.vitals_buffer.get_recent_readings(reading.user_id, 2)) == 2:
            prev_reading = self.vitals_buffer.get_recent_readings(reading.user_id, 2)[0]
            hr_change = abs(reading.heart_rate - prev_reading.heart_rate)
            spo2_change = abs(reading.spo2 - prev_reading.spo2)
            
            if hr_change > 30:
                anomalies.append(AnomalyAlert(
                    user_id=reading.user_id,
                    alert_type="sudden_hr_change",
                    severity="medium",
                    message=f"Sudden heart rate change: {hr_change} BPM",
                    vitals_reading=reading,
                    confidence=0.7,
                    timestamp=datetime.now(),
                    recommendations=["Check device placement", "Remain still during measurement"]
                ))
            
            if spo2_change > 5:
                anomalies.append(AnomalyAlert(
                    user_id=reading.user_id,
                    alert_type="sudden_spo2_change",
                    severity="high",
                    message=f"Sudden SpO2 change: {spo2_change}%",
                    vitals_reading=reading,
                    confidence=0.8,
                    timestamp=datetime.now(),
                    recommendations=["Check sensor placement", "Ensure proper breathing"]
                ))
        
        return anomalies

# Initialize detector
detector = AnomalyDetector()

@app.get("/")
async def root():
    return {"message": "AyurSutra Vitals Anomaly Detector", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now()}

@app.post("/detect", response_model=AnomalyDetectionResponse)
async def detect_anomalies(reading: VitalsReading):
    """Detect anomalies in vitals reading"""
    logger.info(f"Processing vitals reading for user: {reading.user_id}")
    
    try:
        result = detector.detect_anomalies(reading)
        
        if result.is_anomaly:
            logger.warning(f"Anomalies detected for user {reading.user_id}: {len(result.anomalies)} alerts")
        
        return result
    
    except Exception as e:
        logger.error(f"Error detecting anomalies: {str(e)}")
        raise HTTPException(status_code=500, detail="Anomaly detection failed")

@app.post("/thresholds")
async def set_user_thresholds(config: ThresholdConfig):
    """Set custom thresholds for a user"""
    detector.set_user_thresholds(config)
    return {"message": f"Thresholds updated for user {config.user_id}"}

@app.get("/thresholds/{user_id}")
async def get_user_thresholds(user_id: str):
    """Get current thresholds for a user"""
    thresholds = detector.get_user_thresholds(user_id)
    return {"user_id": user_id, "thresholds": thresholds}

@app.get("/statistics/{user_id}")
async def get_user_statistics(user_id: str, minutes: int = 5):
    """Get statistical summary of recent readings"""
    stats = detector.vitals_buffer.get_statistics(user_id, minutes)
    return {"user_id": user_id, "statistics": stats, "period_minutes": minutes}

@app.get("/alerts/{user_id}")
async def get_user_alerts(user_id: str, limit: int = 10):
    """Get recent alerts for a user"""
    alerts = detector.alert_history.get(user_id, [])
    recent_alerts = sorted(alerts, key=lambda x: x.timestamp, reverse=True)[:limit]
    return {"user_id": user_id, "alerts": recent_alerts}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)