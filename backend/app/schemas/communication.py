"""
Communication Pydantic Schemas
Data validation for communication/messages
"""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class CommunicationBase(BaseModel):
    """Base communication schema"""
    message: str = Field(..., min_length=1, max_length=5000)


class CommunicationCreate(CommunicationBase):
    """Schema for creating a communication/message"""
    project_id: int = Field(..., gt=0)
    
    class Config:
        from_attributes = True


class CommunicationResponse(BaseModel):
    """Schema for communication response"""
    id: int
    project_id: int
    user_id: int
    message: str
    sentiment: Optional[str]  # positive, neutral, negative
    sentiment_confidence: float
    response_time_hours: Optional[float]
    created_at: datetime
    
    class Config:
        from_attributes = True


class CommunicationAnalysis(BaseModel):
    """Schema for communication analysis results"""
    total_messages: int
    avg_response_time: float
    sentiment_breakdown: dict  # {positive: int, neutral: int, negative: int}
    communication_quality_score: float
    most_positive_message: Optional[str]
    most_negative_message: Optional[str]
    response_time_trend: str  # improving, declining, stable
