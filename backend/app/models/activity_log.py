"""
Activity Log Database Model
For tracking user actions and system events (audit trail)
"""

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, JSON, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from ..database import Base


class ActivityType(str, enum.Enum):
    """Activity type enumeration"""
    # User Actions
    USER_REGISTERED = "user_registered"
    USER_LOGIN = "user_login"
    USER_LOGOUT = "user_logout"
    USER_PROFILE_UPDATED = "user_profile_updated"
    
    # Project Actions
    PROJECT_CREATED = "project_created"
    PROJECT_STARTED = "project_started"
    PROJECT_COMPLETED = "project_completed"
    PROJECT_CANCELLED = "project_cancelled"
    
    # Contract Actions
    CONTRACT_CREATED = "contract_created"
    CONTRACT_SIGNED = "contract_signed"
    CONTRACT_FUNDED = "contract_funded"
    MILESTONE_SUBMITTED = "milestone_submitted"
    MILESTONE_APPROVED = "milestone_approved"
    MILESTONE_REJECTED = "milestone_rejected"
    PAYMENT_RELEASED = "payment_released"
    
    # Dispute Actions
    DISPUTE_RAISED = "dispute_raised"
    DISPUTE_RESOLVED = "dispute_resolved"
    DISPUTE_ESCALATED = "dispute_escalated"
    
    # Trust Score Actions
    TRUST_SCORE_CALCULATED = "trust_score_calculated"
    TRUST_SCORE_UPDATED = "trust_score_updated"
    FRAUD_DETECTED = "fraud_detected"
    
    # Communication Actions
    MESSAGE_SENT = "message_sent"
    FILE_UPLOADED = "file_uploaded"
    FILE_DOWNLOADED = "file_downloaded"
    
    # System Actions
    BLOCKCHAIN_TRANSACTION = "blockchain_transaction"
    IPFS_UPLOAD = "ipfs_upload"
    EMAIL_SENT = "email_sent"
    NOTIFICATION_SENT = "notification_sent"


class ActivityLog(Base):
    """Activity log model for audit trail"""
    
    __tablename__ = "activity_logs"
    
    # Primary Key
    id = Column(Integer, primary_key=True, index=True)
    
    # Foreign Keys
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True, index=True)
    
    # Activity Details
    activity_type = Column(
        Enum(ActivityType, native_enum=False, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        index=True
    )
    description = Column(Text, nullable=False)
    
    # Additional Context
    entity_type = Column(String, nullable=True)  # User, Project, Contract, etc.
    entity_id = Column(String, nullable=True)
    
    # Request Information
    ip_address = Column(String, nullable=True)
    user_agent = Column(String, nullable=True)
    request_method = Column(String, nullable=True)  # GET, POST, PUT, DELETE
    request_path = Column(String, nullable=True)
    
    # Response Information
    status_code = Column(Integer, nullable=True)
    response_time_ms = Column(Integer, nullable=True)
    
    # Additional Data (renamed from metadata to avoid SQLAlchemy reserved word conflict)
    additional_data = Column(JSON, nullable=True)  # Additional flexible data
    
    # Blockchain Integration
    blockchain_tx_hash = Column(String, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # Relationships
    user = relationship("User", backref="activity_logs")
    project = relationship("Project", backref="activity_logs")
    
    def __repr__(self):
        return f"<ActivityLog(id={self.id}, type={self.activity_type}, user_id={self.user_id})>"
    
    @classmethod
    def log_activity(
        cls,
        session,
        activity_type: ActivityType,
        description: str,
        user_id: int = None,
        project_id: int = None,
        entity_type: str = None,
        entity_id: str = None,
        additional_data: dict = None,
        ip_address: str = None,
        user_agent: str = None
    ):
        """
        Helper method to create an activity log entry
        
        Args:
            session: Database session
            activity_type: Type of activity
            description: Human-readable description
            user_id: User ID (optional)
            project_id: Project ID (optional)
            entity_type: Type of entity (optional)
            entity_id: Entity ID (optional)
            additional_data: Additional data (optional)
            ip_address: Request IP (optional)
            user_agent: User agent string (optional)
        
        Returns:
            ActivityLog: Created log entry
        """
        log = cls(
            user_id=user_id,
            project_id=project_id,
            activity_type=activity_type,
            description=description,
            entity_type=entity_type,
            entity_id=entity_id,
            additional_data=additional_data,
            ip_address=ip_address,
            user_agent=user_agent
        )
        session.add(log)
        session.commit()
        return log
