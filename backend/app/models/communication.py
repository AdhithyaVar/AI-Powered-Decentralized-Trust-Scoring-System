"""
Communication Database Model
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..database import Base


class Communication(Base):
    """Communication/Message model for project communications"""
    
    __tablename__ = "communications"
    
    # Primary Key
    id = Column(Integer, primary_key=True, index=True)
    
    # Foreign Keys
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Message Content
    message = Column(Text, nullable=False)
    
    # NLP Sentiment Analysis
    sentiment = Column(String, nullable=True)  # positive, neutral, negative
    sentiment_confidence = Column(Float, default=0.0)  # 0-1
    
    # Response Metrics
    response_time_hours = Column(Float, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # Relationships
    project = relationship("Project", back_populates="communications")
    user = relationship("User", back_populates="communications")
    
    def __repr__(self):
        return f"<Communication(id={self.id}, project_id={self.project_id}, sentiment={self.sentiment})>"
