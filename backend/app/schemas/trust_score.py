"""
Trust Score Pydantic Schemas
Data validation for trust score operations
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime


class TrustScoreResponse(BaseModel):
    """Schema for trust score response"""
    id: int
    user_id: int
    trust_score: float = Field(..., ge=0.0, le=100.0)
    confidence: float = Field(..., ge=0.0, le=100.0)
    score_category: str  # Excellent, Good, Average, Below Average, Poor
    
    # Detailed scores
    communication_score: float = Field(..., ge=0.0, le=100.0)
    quality_score: Optional[float] = Field(None, ge=0.0, le=100.0)
    timeliness_score: Optional[float] = Field(None, ge=0.0, le=100.0)
    reliability_score: Optional[float] = Field(None, ge=0.0, le=100.0)
    
    # Fraud risk
    fraud_risk_score: float = Field(..., ge=0.0, le=100.0)
    fraud_risk_level: str  # Low, Medium, High, Critical
    is_suspicious: bool
    
    # Blockchain
    blockchain_hash: Optional[str]
    blockchain_verified: bool
    
    # Model information
    model_version: str
    model_used: Optional[str]
    
    # Explanation (XAI)
    explanation: Optional[Dict[str, Any]]
    
    # Performance
    processing_time_ms: float
    
    # Timestamps
    created_at: datetime
    updated_at: Optional[datetime]
    
    model_config = {
        "from_attributes": True,
        "protected_namespaces": ()
    }


class TrustScoreCalculateRequest(BaseModel):
    """Schema for requesting trust score calculation"""
    user_id: int = Field(..., gt=0)
    include_explanation: bool = Field(default=True)
    store_on_blockchain: bool = Field(default=True)


class TrustScoreHistory(BaseModel):
    """Schema for trust score history"""
    user_id: int
    scores: list[TrustScoreResponse]
    trend: str  # improving, declining, stable
    avg_score: float
    score_changes: list[float]


class TrustScoreComparison(BaseModel):
    """Schema for comparing trust scores"""
    user1_id: int
    user2_id: int
    user1_score: float
    user2_score: float
    difference: float
    recommendation: str
