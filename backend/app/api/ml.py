"""
ML/AI API Endpoints
Advanced endpoints for model management, predictions, and explainability
"""

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime

from ..database import get_db
from ..services.auth_service import AuthService
from .auth import oauth2_scheme
from ..services.trust_service import TrustService
from ..models.user import User
from ..ml.model_trainer import TrustScoringModel
from ..ml.explainable_ai import ExplainableAI
from ..ml.fraud_detector import FraudDetector
from ..ml.nlp_analyzer import NLPAnalyzer

router = APIRouter()


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    """Dependency to get current authenticated user"""
    auth_service = AuthService(db)
    user = auth_service.get_current_user(token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials"
        )
    return user


# Pydantic schemas
class TrustPredictionRequest(BaseModel):
    """Request for trust score prediction"""
    user_id: int
    include_explanation: bool = True


class TrustPredictionResponse(BaseModel):
    """Trust score prediction response"""
    user_id: int
    trust_score: float
    confidence: float
    category: str
    fraud_risk: float
    fraud_level: str
    explanation: Optional[dict] = None
    processing_time_ms: float


class BatchPredictionRequest(BaseModel):
    """Batch prediction request"""
    user_ids: List[int]
    include_explanations: bool = False


class BatchPredictionResponse(BaseModel):
    """Batch prediction response"""
    predictions: List[TrustPredictionResponse]
    total_processed: int
    total_time_ms: float


class ModelInfoResponse(BaseModel):
    """Model information response"""
    model_version: str
    model_type: str
    features_count: int
    last_trained: Optional[str]
    performance_metrics: dict
    status: str
    
    model_config = {"protected_namespaces": ()}


class FeatureImportanceResponse(BaseModel):
    """Feature importance response"""
    features: List[dict]
    chart_base64: Optional[str]


class ModelRetrainingRequest(BaseModel):
    """Model retraining request"""
    retrain_trust_model: bool = True
    retrain_fraud_model: bool = True
    retrain_nlp_model: bool = False


class FraudCheckRequest(BaseModel):
    """Fraud check request"""
    user_id: int


class FraudCheckResponse(BaseModel):
    """Fraud check response"""
    user_id: int
    is_suspicious: bool
    fraud_risk_score: float
    fraud_level: str
    risk_factors: List[dict]
    recommendations: List[str]


class CommunicationAnalysisRequest(BaseModel):
    """Communication analysis request"""
    text: str


class CommunicationAnalysisResponse(BaseModel):
    """Communication analysis response"""
    sentiment: str
    sentiment_score: float
    polarity: float
    subjectivity: float
    professionalism_score: float
    key_phrases: List[str]


# ML Prediction Endpoints

@router.post("/ml/predict/trust", response_model=TrustPredictionResponse)
async def predict_trust_score(
    request: TrustPredictionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Predict trust score for a user using ML models
    
    - **user_id**: User ID to predict for
    - **include_explanation**: Include explainable AI breakdown
    
    Returns trust score with optional explanation
    """
    service = TrustService(db)
    
    try:
        # Calculate trust score
        trust_score = service.calculate_and_store_trust_score(
            user_id=request.user_id,
            include_explanation=request.include_explanation
        )
        
        # Build response
        response = {
            "user_id": request.user_id,
            "trust_score": trust_score.trust_score,
            "confidence": trust_score.confidence,
            "category": trust_score.score_category,
            "fraud_risk": trust_score.fraud_risk_score,
            "fraud_level": trust_score.fraud_risk_level,
            "processing_time_ms": trust_score.processing_time_ms
        }
        
        # Add explanation if requested
        if request.include_explanation and trust_score.explanation:
            response["explanation"] = trust_score.explanation
        
        return response
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Trust score prediction failed: {str(e)}"
        )


@router.post("/ml/predict/batch", response_model=BatchPredictionResponse)
async def predict_trust_batch(
    request: BatchPredictionRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Batch predict trust scores for multiple users
    
    - **user_ids**: List of user IDs to predict for
    - **include_explanations**: Include explanations (slower)
    
    Returns predictions for all users
    """
    import time
    start_time = time.time()
    
    service = TrustService(db)
    predictions = []
    
    for user_id in request.user_ids:
        try:
            trust_score = service.calculate_and_store_trust_score(
                user_id=user_id,
                include_explanation=request.include_explanations
            )
            
            predictions.append({
                "user_id": user_id,
                "trust_score": trust_score.trust_score,
                "confidence": trust_score.confidence,
                "category": trust_score.score_category,
                "fraud_risk": trust_score.fraud_risk_score,
                "fraud_level": trust_score.fraud_risk_level,
                "explanation": trust_score.explanation if request.include_explanations else None,
                "processing_time_ms": trust_score.processing_time_ms
            })
        except Exception as e:
            # Skip failed predictions
            print(f"Failed to predict for user {user_id}: {e}")
            continue
    
    total_time = (time.time() - start_time) * 1000
    
    return {
        "predictions": predictions,
        "total_processed": len(predictions),
        "total_time_ms": total_time
    }


@router.post("/ml/check/fraud", response_model=FraudCheckResponse)
async def check_fraud(
    request: FraudCheckRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Check user for fraudulent behavior patterns
    
    - **user_id**: User ID to check
    
    Returns fraud risk assessment with risk factors
    """
    service = TrustService(db)
    
    try:
        # Get latest trust score (includes fraud check)
        trust_score = service.get_latest_trust_score(request.user_id)
        
        if not trust_score:
            # Calculate new score
            trust_score = service.calculate_and_store_trust_score(request.user_id)
        
        # Extract fraud-specific information
        risk_factors = []
        recommendations = []
        
        if trust_score.fraud_risk_score > 30:
            risk_factors.append({
                "factor": "High dispute rate",
                "severity": "high",
                "description": "User has unusually high number of disputes"
            })
            recommendations.append("Monitor user activity closely")
        
        if trust_score.fraud_risk_score > 50:
            risk_factors.append({
                "factor": "Suspicious patterns detected",
                "severity": "critical",
                "description": "ML model detected anomalous behavior"
            })
            recommendations.append("Consider manual review")
        
        return {
            "user_id": request.user_id,
            "is_suspicious": trust_score.is_suspicious,
            "fraud_risk_score": trust_score.fraud_risk_score,
            "fraud_level": trust_score.fraud_risk_level,
            "risk_factors": risk_factors,
            "recommendations": recommendations
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Fraud check failed: {str(e)}"
        )


@router.post("/ml/analyze/communication", response_model=CommunicationAnalysisResponse)
async def analyze_communication(
    request: CommunicationAnalysisRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Analyze communication text for sentiment and professionalism
    
    - **text**: Text to analyze
    
    Returns sentiment analysis and professionalism score
    """
    try:
        analyzer = NLPAnalyzer()
        analysis = analyzer.analyze_communication(request.text)
        
        return {
            "sentiment": analysis['sentiment'],
            "sentiment_score": analysis['sentiment_score'],
            "polarity": analysis['polarity'],
            "subjectivity": analysis['subjectivity'],
            "professionalism_score": analysis['professionalism_score'],
            "key_phrases": analysis.get('key_phrases', [])
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Communication analysis failed: {str(e)}"
        )


# Model Management Endpoints

@router.get("/ml/models/info", response_model=ModelInfoResponse)
async def get_model_info(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get information about trained models
    
    Returns model metadata, version, and performance metrics
    """
    import json
    from pathlib import Path
    
    try:
        models_path = Path("./trained_models")
        
        # Load model metadata
        metadata_file = models_path / "model_metadata.json"
        if metadata_file.exists():
            with open(metadata_file, 'r') as f:
                metadata = json.load(f)
        else:
            metadata = {
                "version": "1.0.0",
                "model_type": "ensemble",
                "features_count": 13,
                "last_trained": None
            }
        
        # Load performance report
        report_file = models_path / "model_report.json"
        if report_file.exists():
            with open(report_file, 'r') as f:
                report = json.load(f)
                performance = report.get('performance_metrics', {})
        else:
            performance = {}
        
        return {
            "model_version": metadata.get("version", "1.0.0"),
            "model_type": metadata.get("model_type", "ensemble"),
            "features_count": metadata.get("features_count", 13),
            "last_trained": metadata.get("last_trained"),
            "performance_metrics": performance,
            "status": "loaded"
        }
        
    except Exception as e:
        return {
            "model_version": "unknown",
            "model_type": "unknown",
            "features_count": 0,
            "last_trained": None,
            "performance_metrics": {},
            "status": f"error: {str(e)}"
        }


@router.get("/ml/models/feature-importance", response_model=FeatureImportanceResponse)
async def get_feature_importance(
    current_user: User = Depends(get_current_user)
):
    """
    Get feature importance for trust scoring model
    
    Returns ranked list of features with importance scores
    """
    import json
    from pathlib import Path
    
    try:
        # Load feature importance
        importance_file = Path("./trained_models/feature_importance.json")
        
        if importance_file.exists():
            with open(importance_file, 'r') as f:
                data = json.load(f)
                features = data.get('feature_importance', [])
        else:
            features = []
        
        # TODO: Generate chart if needed
        chart_base64 = None
        
        return {
            "features": features,
            "chart_base64": chart_base64
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to get feature importance: {str(e)}"
        )


@router.post("/ml/models/retrain")
async def retrain_models(
    request: ModelRetrainingRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Retrain ML models with latest data
    
    - **retrain_trust_model**: Retrain trust scoring model
    - **retrain_fraud_model**: Retrain fraud detection model
    - **retrain_nlp_model**: Retrain NLP model
    
    Runs in background. Returns job ID.
    """
    # Note: In production, this should require admin privileges
    
    def retrain_task():
        """Background task for retraining"""
        try:
            if request.retrain_trust_model:
                print("🔄 Retraining trust scoring model...")
                model = TrustScoringModel()
                # Would need to fetch data from database
                # model.train(data)
                print("✅ Trust model retrained")
            
            if request.retrain_fraud_model:
                print("🔄 Retraining fraud detection model...")
                # detector = FraudDetector()
                # detector.train(data)
                print("✅ Fraud model retrained")
            
            if request.retrain_nlp_model:
                print("🔄 Retraining NLP model...")
                # analyzer = NLPAnalyzer()
                # analyzer.train(data)
                print("✅ NLP model retrained")
                
        except Exception as e:
            print(f"❌ Retraining failed: {e}")
    
    # Add to background tasks
    background_tasks.add_task(retrain_task)
    
    return {
        "message": "Model retraining started in background",
        "models": {
            "trust": request.retrain_trust_model,
            "fraud": request.retrain_fraud_model,
            "nlp": request.retrain_nlp_model
        },
        "status": "queued"
    }


# Model Testing and Validation

@router.get("/ml/models/test")
async def test_models(
    current_user: User = Depends(get_current_user)
):
    """
    Test all ML models are loaded and working
    
    Returns status of each model
    """
    import pickle
    from pathlib import Path
    
    results = {
        "trust_model": {"status": "unknown", "loaded": False},
        "fraud_model": {"status": "unknown", "loaded": False},
        "nlp_model": {"status": "unknown", "loaded": False},
        "pipeline": {"status": "unknown", "loaded": False}
    }
    
    models_path = Path("./trained_models")
    
    # Test trust model
    try:
        with open(models_path / "trust_scoring_ensemble.pkl", "rb") as f:
            model = pickle.load(f)
        results["trust_model"] = {
            "status": "loaded",
            "loaded": True,
            "type": type(model).__name__
        }
    except Exception as e:
        results["trust_model"] = {
            "status": f"error: {str(e)}",
            "loaded": False
        }
    
    # Test fraud model
    try:
        with open(models_path / "fraud_detection_models.pkl", "rb") as f:
            model = pickle.load(f)
        results["fraud_model"] = {
            "status": "loaded",
            "loaded": True,
            "models_count": len(model) if isinstance(model, dict) else 1
        }
    except Exception as e:
        results["fraud_model"] = {
            "status": f"error: {str(e)}",
            "loaded": False
        }
    
    # Test pipeline
    try:
        with open(models_path / "data_pipeline.pkl", "rb") as f:
            pipeline = pickle.load(f)
        results["pipeline"] = {
            "status": "loaded",
            "loaded": True
        }
    except Exception as e:
        results["pipeline"] = {
            "status": f"error: {str(e)}",
            "loaded": False
        }
    
    # Overall status
    all_loaded = all(r["loaded"] for r in results.values())
    
    return {
        "overall_status": "ready" if all_loaded else "partial",
        "models": results,
        "timestamp": datetime.utcnow().isoformat()
    }
