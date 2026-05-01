"""
AyurSutra Care - AI Questionnaire Recommender Service
FastAPI microservice for personalized therapy recommendations
"""

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any
import logging
import numpy as np
from datetime import datetime
import joblib
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="AyurSutra AI Questionnaire Service",
    description="AI-powered therapy recommendation system",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic models
class QuestionnaireResponse(BaseModel):
    question_id: str
    answer: Any
    confidence: Optional[float] = None

class QuestionnaireRequest(BaseModel):
    user_id: str
    responses: List[QuestionnaireResponse]
    user_profile: Optional[Dict[str, Any]] = None

class TherapyRecommendation(BaseModel):
    therapy_type: str
    therapy_name: str
    intensity: int = Field(..., ge=1, le=10)
    duration_minutes: int
    frequency_per_week: int
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    reasoning: str
    contraindications: List[str] = []

class RecommendationResponse(BaseModel):
    user_id: str
    recommendations: List[TherapyRecommendation]
    overall_confidence: float
    generated_at: datetime
    model_version: str

# Therapy types and configurations
THERAPY_TYPES = {
    "panchakarma": {
        "abhyanga": {"base_duration": 45, "intensity_range": (3, 8)},
        "shirodhara": {"base_duration": 30, "intensity_range": (2, 6)},
        "swedana": {"base_duration": 20, "intensity_range": (4, 9)},
        "nasya": {"base_duration": 15, "intensity_range": (2, 5)},
        "basti": {"base_duration": 60, "intensity_range": (5, 10)}
    },
    "light_therapy": {
        "red_light": {"base_duration": 20, "intensity_range": (3, 8)},
        "blue_light": {"base_duration": 15, "intensity_range": (2, 6)},
        "infrared": {"base_duration": 25, "intensity_range": (4, 9)},
        "full_spectrum": {"base_duration": 30, "intensity_range": (3, 7)}
    },
    "sound_therapy": {
        "binaural_beats": {"base_duration": 30, "intensity_range": (2, 7)},
        "tibetan_bowls": {"base_duration": 45, "intensity_range": (3, 8)},
        "nature_sounds": {"base_duration": 60, "intensity_range": (1, 5)},
        "vedic_chants": {"base_duration": 40, "intensity_range": (3, 9)}
    },
    "arvr_therapy": {
        "meditation_vr": {"base_duration": 20, "intensity_range": (2, 6)},
        "phobia_exposure": {"base_duration": 15, "intensity_range": (4, 9)},
        "stress_relief_ar": {"base_duration": 25, "intensity_range": (3, 7)},
        "breathing_exercises": {"base_duration": 10, "intensity_range": (1, 5)}
    }
}

# Dosha assessment mapping
DOSHA_QUESTIONS = {
    "body_type": {"vata": ["thin", "light"], "pitta": ["medium", "athletic"], "kapha": ["heavy", "sturdy"]},
    "skin_type": {"vata": ["dry", "rough"], "pitta": ["oily", "sensitive"], "kapha": ["smooth", "thick"]},
    "digestion": {"vata": ["irregular", "gas"], "pitta": ["strong", "acidic"], "kapha": ["slow", "heavy"]},
    "sleep_pattern": {"vata": ["light", "restless"], "pitta": ["moderate", "dreams"], "kapha": ["deep", "long"]},
    "stress_response": {"vata": ["anxious", "worried"], "pitta": ["angry", "irritable"], "kapha": ["withdrawn", "lethargic"]}
}

class RecommendationEngine:
    def __init__(self):
        self.model_version = "1.0.0"
        # In production, load pre-trained ML models
        # self.ml_model = joblib.load('recommendation_model.pkl')
        
    def assess_dosha(self, responses: List[QuestionnaireResponse]) -> Dict[str, float]:
        """Assess user's dosha constitution based on questionnaire responses"""
        dosha_scores = {"vata": 0.0, "pitta": 0.0, "kapha": 0.0}
        total_questions = 0
        
        for response in responses:
            if response.question_id in DOSHA_QUESTIONS:
                answer = str(response.answer).lower()
                total_questions += 1
                
                for dosha, keywords in DOSHA_QUESTIONS[response.question_id].items():
                    if any(keyword in answer for keyword in keywords):
                        dosha_scores[dosha] += 1.0
        
        # Normalize scores
        if total_questions > 0:
            for dosha in dosha_scores:
                dosha_scores[dosha] /= total_questions
        
        return dosha_scores
    
    def extract_health_conditions(self, responses: List[QuestionnaireResponse]) -> List[str]:
        """Extract health conditions from questionnaire responses"""
        conditions = []
        
        for response in responses:
            if response.question_id == "health_conditions":
                if isinstance(response.answer, list):
                    conditions.extend(response.answer)
                else:
                    conditions.append(str(response.answer))
            elif response.question_id == "symptoms":
                if isinstance(response.answer, list):
                    conditions.extend(response.answer)
        
        return [condition.lower().strip() for condition in conditions if condition]
    
    def calculate_therapy_suitability(self, dosha_scores: Dict[str, float], 
                                    conditions: List[str]) -> Dict[str, float]:
        """Calculate suitability scores for different therapy types"""
        suitability = {}
        
        # Panchakarma recommendations based on dosha
        if dosha_scores["vata"] > 0.4:
            suitability["abhyanga"] = 0.9
            suitability["shirodhara"] = 0.8
            suitability["basti"] = 0.7
        
        if dosha_scores["pitta"] > 0.4:
            suitability["shirodhara"] = 0.9
            suitability["abhyanga"] = 0.7
            suitability["blue_light"] = 0.8
        
        if dosha_scores["kapha"] > 0.4:
            suitability["swedana"] = 0.9
            suitability["nasya"] = 0.7
            suitability["infrared"] = 0.8
        
        # Condition-specific recommendations
        condition_therapy_map = {
            "anxiety": {"binaural_beats": 0.9, "meditation_vr": 0.8, "breathing_exercises": 0.9},
            "stress": {"shirodhara": 0.9, "nature_sounds": 0.8, "stress_relief_ar": 0.8},
            "insomnia": {"red_light": 0.7, "tibetan_bowls": 0.8, "meditation_vr": 0.7},
            "depression": {"full_spectrum": 0.8, "vedic_chants": 0.7, "phobia_exposure": 0.6},
            "chronic_pain": {"infrared": 0.9, "abhyanga": 0.8, "swedana": 0.7},
            "hypertension": {"binaural_beats": 0.8, "breathing_exercises": 0.9, "nature_sounds": 0.7}
        }
        
        for condition in conditions:
            if condition in condition_therapy_map:
                for therapy, score in condition_therapy_map[condition].items():
                    suitability[therapy] = max(suitability.get(therapy, 0), score)
        
        return suitability
    
    def generate_recommendations(self, request: QuestionnaireRequest) -> RecommendationResponse:
        """Generate personalized therapy recommendations"""
        try:
            # Assess dosha constitution
            dosha_scores = self.assess_dosha(request.responses)
            dominant_dosha = max(dosha_scores, key=dosha_scores.get)
            
            # Extract health conditions
            conditions = self.extract_health_conditions(request.responses)
            
            # Calculate therapy suitability
            suitability_scores = self.calculate_therapy_suitability(dosha_scores, conditions)
            
            # Generate recommendations
            recommendations = []
            overall_confidence = 0.0
            
            # Sort therapies by suitability score
            sorted_therapies = sorted(suitability_scores.items(), key=lambda x: x[1], reverse=True)
            
            for therapy_name, confidence in sorted_therapies[:5]:  # Top 5 recommendations
                therapy_type = self._get_therapy_type(therapy_name)
                if therapy_type and therapy_name in THERAPY_TYPES[therapy_type]:
                    
                    therapy_config = THERAPY_TYPES[therapy_type][therapy_name]
                    intensity = self._calculate_intensity(confidence, dosha_scores, conditions)
                    duration = self._calculate_duration(therapy_config["base_duration"], intensity)
                    frequency = self._calculate_frequency(therapy_type, confidence)
                    
                    recommendation = TherapyRecommendation(
                        therapy_type=therapy_type,
                        therapy_name=therapy_name,
                        intensity=intensity,
                        duration_minutes=duration,
                        frequency_per_week=frequency,
                        confidence_score=confidence,
                        reasoning=self._generate_reasoning(therapy_name, dominant_dosha, conditions),
                        contraindications=self._get_contraindications(therapy_name, conditions)
                    )
                    
                    recommendations.append(recommendation)
                    overall_confidence += confidence
            
            if recommendations:
                overall_confidence /= len(recommendations)
            
            return RecommendationResponse(
                user_id=request.user_id,
                recommendations=recommendations,
                overall_confidence=overall_confidence,
                generated_at=datetime.now(),
                model_version=self.model_version
            )
            
        except Exception as e:
            logger.error(f"Error generating recommendations: {str(e)}")
            raise HTTPException(status_code=500, detail="Failed to generate recommendations")
    
    def _get_therapy_type(self, therapy_name: str) -> Optional[str]:
        """Get therapy type for a given therapy name"""
        for therapy_type, therapies in THERAPY_TYPES.items():
            if therapy_name in therapies:
                return therapy_type
        return None
    
    def _calculate_intensity(self, confidence: float, dosha_scores: Dict[str, float], 
                           conditions: List[str]) -> int:
        """Calculate therapy intensity based on confidence and user profile"""
        base_intensity = int(confidence * 10)
        
        # Adjust based on dominant dosha
        dominant_dosha = max(dosha_scores, key=dosha_scores.get)
        if dominant_dosha == "vata":
            base_intensity = max(1, base_intensity - 2)  # Gentler for vata
        elif dominant_dosha == "kapha":
            base_intensity = min(10, base_intensity + 2)  # Stronger for kapha
        
        # Adjust for sensitive conditions
        sensitive_conditions = ["anxiety", "hypertension", "chronic_pain"]
        if any(condition in sensitive_conditions for condition in conditions):
            base_intensity = max(1, base_intensity - 1)
        
        return max(1, min(10, base_intensity))
    
    def _calculate_duration(self, base_duration: int, intensity: int) -> int:
        """Calculate therapy duration based on base duration and intensity"""
        duration_modifier = 1.0 + (intensity - 5) * 0.1
        return int(base_duration * duration_modifier)
    
    def _calculate_frequency(self, therapy_type: str, confidence: float) -> int:
        """Calculate therapy frequency per week"""
        base_frequency = {
            "panchakarma": 3,
            "light_therapy": 5,
            "sound_therapy": 4,
            "arvr_therapy": 3
        }
        
        frequency = base_frequency.get(therapy_type, 3)
        if confidence > 0.8:
            frequency += 1
        elif confidence < 0.5:
            frequency = max(1, frequency - 1)
        
        return min(7, frequency)
    
    def _generate_reasoning(self, therapy_name: str, dominant_dosha: str, 
                          conditions: List[str]) -> str:
        """Generate reasoning for therapy recommendation"""
        reasoning_parts = []
        
        reasoning_parts.append(f"Recommended based on {dominant_dosha} constitution")
        
        if conditions:
            reasoning_parts.append(f"Addresses conditions: {', '.join(conditions[:3])}")
        
        therapy_benefits = {
            "abhyanga": "promotes circulation and nervous system balance",
            "shirodhara": "calms the mind and reduces stress",
            "swedana": "eliminates toxins and improves circulation",
            "red_light": "reduces inflammation and promotes healing",
            "binaural_beats": "synchronizes brainwaves for relaxation",
            "meditation_vr": "provides immersive mindfulness experience"
        }
        
        if therapy_name in therapy_benefits:
            reasoning_parts.append(therapy_benefits[therapy_name])
        
        return ". ".join(reasoning_parts) + "."
    
    def _get_contraindications(self, therapy_name: str, conditions: List[str]) -> List[str]:
        """Get contraindications for therapy based on conditions"""
        contraindications_map = {
            "swedana": ["hypertension", "heart_disease", "pregnancy"],
            "basti": ["inflammatory_bowel_disease", "severe_constipation"],
            "infrared": ["skin_cancer", "pregnancy", "metal_implants"],
            "phobia_exposure": ["severe_ptsd", "psychosis", "severe_anxiety"]
        }
        
        contraindications = []
        if therapy_name in contraindications_map:
            for condition in conditions:
                if condition in contraindications_map[therapy_name]:
                    contraindications.append(f"Not recommended for {condition}")
        
        return contraindications

# Initialize recommendation engine
recommendation_engine = RecommendationEngine()

@app.get("/")
async def root():
    return {"message": "AyurSutra AI Questionnaire Service", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now()}

@app.post("/recommend", response_model=RecommendationResponse)
async def get_recommendations(request: QuestionnaireRequest):
    """Generate personalized therapy recommendations based on questionnaire responses"""
    logger.info(f"Generating recommendations for user: {request.user_id}")
    
    if not request.responses:
        raise HTTPException(status_code=400, detail="No questionnaire responses provided")
    
    try:
        recommendations = recommendation_engine.generate_recommendations(request)
        logger.info(f"Generated {len(recommendations.recommendations)} recommendations for user {request.user_id}")
        return recommendations
    
    except Exception as e:
        logger.error(f"Error processing recommendation request: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/therapies")
async def get_available_therapies():
    """Get list of available therapy types and options"""
    return {"therapy_types": THERAPY_TYPES}

@app.get("/questionnaire/template")
async def get_questionnaire_template():
    """Get questionnaire template for frontend"""
    template = {
        "sections": [
            {
                "section": "constitution",
                "title": "Constitutional Assessment",
                "questions": [
                    {"id": "body_type", "question": "How would you describe your body type?", 
                     "type": "single_choice", "options": ["thin", "medium", "heavy"]},
                    {"id": "skin_type", "question": "How would you describe your skin?", 
                     "type": "single_choice", "options": ["dry", "oily", "smooth"]},
                    {"id": "digestion", "question": "How is your digestion typically?", 
                     "type": "single_choice", "options": ["irregular", "strong", "slow"]},
                    {"id": "sleep_pattern", "question": "How would you describe your sleep?", 
                     "type": "single_choice", "options": ["light", "moderate", "deep"]},
                    {"id": "stress_response", "question": "How do you typically respond to stress?", 
                     "type": "single_choice", "options": ["anxious", "angry", "withdrawn"]}
                ]
            },
            {
                "section": "health",
                "title": "Health Information",
                "questions": [
                    {"id": "health_conditions", "question": "Do you have any current health conditions?", 
                     "type": "multiple_choice", "options": ["anxiety", "stress", "insomnia", "depression", "chronic_pain", "hypertension"]},
                    {"id": "symptoms", "question": "What symptoms are you currently experiencing?", 
                     "type": "multiple_choice", "options": ["fatigue", "headaches", "joint_pain", "digestive_issues", "mood_swings"]},
                    {"id": "medications", "question": "Are you currently taking any medications?", 
                     "type": "text"},
                    {"id": "therapy_experience", "question": "Have you tried any alternative therapies before?", 
                     "type": "multiple_choice", "options": ["massage", "meditation", "yoga", "acupuncture", "none"]}
                ]
            }
        ]
    }
    return template

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)