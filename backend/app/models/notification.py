"""
Notification Database Model
For user notifications and system alerts
"""

from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from ..database import Base


class NotificationType(str, enum.Enum):
    """Notification type enumeration"""
    PROJECT_INVITE = "project_invite"
    PROJECT_STARTED = "project_started"
    PROJECT_COMPLETED = "project_completed"
    MILESTONE_COMPLETED = "milestone_completed"
    PAYMENT_RECEIVED = "payment_received"
    PAYMENT_RELEASED = "payment_released"
    DISPUTE_RAISED = "dispute_raised"
    DISPUTE_RESOLVED = "dispute_resolved"
    TRUST_SCORE_UPDATED = "trust_score_updated"
    MESSAGE_RECEIVED = "message_received"
    CONTRACT_SIGNED = "contract_signed"
    DEADLINE_REMINDER = "deadline_reminder"
    SYSTEM_ALERT = "system_alert"


class NotificationPriority(str, enum.Enum):
    """Notification priority levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class Notification(Base):
    """Notification model for user alerts"""
    
    __tablename__ = "notifications"
    
    # Primary Key
    id = Column(Integer, primary_key=True, index=True)
    
    # Foreign Key
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Notification Details
    type = Column(
        Enum(NotificationType, native_enum=False, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        index=True
    )
    priority = Column(
        Enum(NotificationPriority, native_enum=False, values_callable=lambda x: [e.value for e in x]),
        default=NotificationPriority.MEDIUM
    )
    
    # Content
    title = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    link = Column(String, nullable=True)  # Link to related resource
    
    # Reference IDs (for linking to related entities)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True)
    contract_id = Column(String, nullable=True)
    
    # Status
    is_read = Column(Boolean, default=False, index=True)
    is_archived = Column(Boolean, default=False)
    read_at = Column(DateTime(timezone=True), nullable=True)
    
    # Email notification
    email_sent = Column(Boolean, default=False)
    email_sent_at = Column(DateTime(timezone=True), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)  # Auto-delete old notifications
    
    # Relationships
    user = relationship("User", back_populates="notifications")
    project = relationship("Project", backref="notifications")
    
    def __repr__(self):
        return f"<Notification(id={self.id}, user_id={self.user_id}, type={self.type}, read={self.is_read})>"
    
    def mark_as_read(self):
        """Mark notification as read"""
        self.is_read = True
        self.read_at = func.now()
    
    def archive(self):
        """Archive notification"""
        self.is_archived = True
