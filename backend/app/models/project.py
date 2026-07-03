"""
Project Database Model
"""

from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from ..database import Base


class ProjectStatus(str, enum.Enum):
    """Project status enumeration"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    DISPUTED = "disputed"
    CANCELLED = "cancelled"


class Project(Base):
    """Project model"""
    
    __tablename__ = "projects"
    
    # Primary Key
    id = Column(Integer, primary_key=True, index=True)
    
    # Foreign Keys
    freelancer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    client_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Project Details
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    project_value = Column(Float, default=0.0)
    
    # Status
    status = Column(Enum(ProjectStatus, native_enum=False, values_callable=lambda x: [e.value for e in x]), default=ProjectStatus.PENDING)
    
    # Timeline
    deadline_days = Column(Integer, nullable=False)
    completion_time_days = Column(Float, nullable=True)
    delivered_on_time = Column(Boolean, default=False)
    
    # Quality Metrics
    quality_rating = Column(Float, nullable=True)
    communication_rating = Column(Float, nullable=True)
    
    # Dispute Information
    dispute_raised = Column(Boolean, default=False)
    dispute_resolved = Column(Boolean, default=False)
    dispute_resolution = Column(Text, nullable=True)
    
    # Payment tracking
    payment_delayed = Column(Boolean, default=False, nullable=True)  # C-3 fix: was never in schema

    # Revisions
    revision_requests = Column(Integer, default=0)
    
    # Communication
    messages_exchanged = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    freelancer = relationship("User", foreign_keys=[freelancer_id], back_populates="projects_as_freelancer")
    client = relationship("User", foreign_keys=[client_id], back_populates="projects_as_client")
    communications = relationship("Communication", back_populates="project")
    
    def __repr__(self):
        return f"<Project(id={self.id}, title={self.title}, status={self.status})>"
