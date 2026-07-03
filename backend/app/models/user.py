"""
User Database Model
"""

from sqlalchemy import Column, Integer, String, Boolean, Float, DateTime, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from ..database import Base


class UserType(str, enum.Enum):
    """User type enumeration"""
    FREELANCER = "freelancer"
    CLIENT = "client"


class User(Base):
    """User model for freelancers and clients"""
    
    __tablename__ = "users"
    
    # Primary Key
    id = Column(Integer, primary_key=True, index=True)
    
    # Basic Information
    email = Column(String, unique=True, index=True, nullable=False)
    username = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String, nullable=True)
    
    # User Type
    user_type = Column(String(20), nullable=False)
    
    # Profile Information
    profile_completeness = Column(Float, default=0.0)
    is_verified = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    
    # Statistics
    total_projects = Column(Integer, default=0)
    completed_projects = Column(Integer, default=0)
    avg_rating = Column(Float, default=0.0)
    response_time_hours = Column(Float, default=0.0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_active = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    projects_as_freelancer = relationship("Project", foreign_keys="[Project.freelancer_id]", back_populates="freelancer")
    projects_as_client = relationship("Project", foreign_keys="[Project.client_id]", back_populates="client")
    trust_scores = relationship("TrustScore", back_populates="user")
    communications = relationship("Communication", back_populates="user")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")
    uploads = relationship("FileUpload", back_populates="user", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<User(id={self.id}, username={self.username}, type={self.user_type})>"
