"""
Trust Score Database Model
"""

from sqlalchemy import Column, Integer, Float, String, DateTime, ForeignKey, JSON, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..database import Base


class TrustScore(Base):
    """Trust Score model for storing user trust assessments"""
    
    __tablename__ = "trust_scores"
    
    # Primary Key
    id = Column(Integer, primary_key=True, index=True)
    
    # Foreign Key
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Trust Score
    trust_score = Column(Float, nullable=False)  # 0-100
    confidence = Column(Float, default=0.0)  # Model confidence 0-100
    score_category = Column(String)  # Excellent, Good, Average, Below Average, Poor
    
    # Detailed Scores
    communication_score = Column(Float, default=0.0)
    quality_score = Column(Float, default=0.0)
    timeliness_score = Column(Float, default=0.0)
    reliability_score = Column(Float, default=0.0)
    
    # Fraud Risk Assessment
    fraud_risk_score = Column(Float, default=0.0)  # 0-100
    fraud_risk_level = Column(String)  # Low, Medium, High, Critical
    is_suspicious = Column(Boolean, default=False)
    
    # Blockchain Integration
    blockchain_hash = Column(String, nullable=True)  # Hash stored on blockchain
    blockchain_verified = Column(Boolean, default=False)
    
    # Model Information
    model_version = Column(String, default="1.0")
    model_used = Column(String)  # Which model generated this score
    
    # Explainable AI
    explanation = Column(JSON, nullable=True)  # Detailed explanation for XAI
    
    # Performance Metrics
    processing_time_ms = Column(Float, default=0.0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="trust_scores")
    
    def __repr__(self):
        return f"<TrustScore(user_id={self.user_id}, score={self.trust_score}, category={self.score_category})>"
