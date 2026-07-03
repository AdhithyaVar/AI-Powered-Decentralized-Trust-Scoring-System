"""
Smart Contract Database Models
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

from ..database import Base


class ContractStatusEnum(enum.Enum):
    """Contract status enumeration"""
    DRAFT = "draft"
    ACTIVE = "active"
    COMPLETED = "completed"
    DISPUTED = "disputed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


class ContractTypeEnum(enum.Enum):
    """Contract type enumeration"""
    FIXED_PRICE = "fixed_price"
    HOURLY = "hourly"
    MILESTONE_BASED = "milestone_based"
    RETAINER = "retainer"


class Contract(Base):
    """Smart Contract database model"""
    __tablename__ = "contracts"
    
    id = Column(Integer, primary_key=True, index=True)
    contract_id = Column(String, unique=True, index=True, nullable=False)
    contract_hash = Column(String, nullable=False)
    
    # Parties
    client_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    freelancer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    
    # Contract details
    contract_type = Column(SQLEnum(ContractTypeEnum), nullable=False)
    status = Column(SQLEnum(ContractStatusEnum), default=ContractStatusEnum.DRAFT)
    total_amount = Column(Float, nullable=False)
    escrow_amount = Column(Float, default=0.0)
    released_amount = Column(Float, default=0.0)
    pending_amount = Column(Float, default=0.0)
    
    # Terms and conditions
    terms = Column(JSON, nullable=False)
    
    # Dates
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    activated_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    # Signatures
    client_signature = Column(String, nullable=True)
    freelancer_signature = Column(String, nullable=True)
    
    # Blockchain reference
    blockchain_tx_hash = Column(String, nullable=True)
    
    # Events log
    events = Column(JSON, default=list)
    
    # Relationships
    client = relationship("User", foreign_keys=[client_id], backref="client_contracts")
    freelancer = relationship("User", foreign_keys=[freelancer_id], backref="freelancer_contracts")
    project = relationship("Project", backref="contracts")
    milestones = relationship("Milestone", back_populates="contract", cascade="all, delete-orphan")
    escrow_transactions = relationship("EscrowTransaction", back_populates="contract")


class Milestone(Base):
    """Milestone database model"""
    __tablename__ = "milestones"
    
    id = Column(Integer, primary_key=True, index=True)
    milestone_id = Column(String, unique=True, index=True, nullable=False)
    contract_id = Column(String, ForeignKey("contracts.contract_id"), nullable=False)
    
    # Milestone details
    title = Column(String, nullable=False)
    description = Column(String, nullable=False)
    amount = Column(Float, nullable=False)
    due_date = Column(DateTime, nullable=False)
    
    # Requirements
    deliverables = Column(JSON, nullable=False)
    acceptance_criteria = Column(JSON, nullable=False)
    
    # Status tracking
    status = Column(String, default="pending")
    progress_percentage = Column(Integer, default=0)
    
    # Submission
    submitted_at = Column(DateTime, nullable=True)
    submission_data = Column(JSON, nullable=True)
    attachments = Column(JSON, default=list)
    
    # Review
    reviewed_at = Column(DateTime, nullable=True)
    reviewer_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    review_feedback = Column(String, nullable=True)
    
    # Approval/Rejection
    approved_at = Column(DateTime, nullable=True)
    approved_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    approval_feedback = Column(String, nullable=True)
    quality_rating = Column(Integer, nullable=True)
    
    rejected_at = Column(DateTime, nullable=True)
    rejected_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    rejection_reason = Column(String, nullable=True)
    required_changes = Column(JSON, nullable=True)
    
    # Completion
    completed_at = Column(DateTime, nullable=True)
    payment_triggered = Column(DateTime, nullable=True)
    
    # Revisions
    revisions = Column(JSON, default=list)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    contract = relationship("Contract", back_populates="milestones")
    reviewer = relationship("User", foreign_keys=[reviewer_id])
    approver = relationship("User", foreign_keys=[approved_by])


class EscrowTransaction(Base):
    """Escrow transaction database model"""
    __tablename__ = "escrow_transactions"
    
    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(String, unique=True, index=True, nullable=False)
    contract_id = Column(String, ForeignKey("contracts.contract_id"), nullable=False)
    
    # Transaction details
    from_user = Column(Integer, ForeignKey("users.id"), nullable=False)
    to_user = Column(Integer, ForeignKey("users.id"), nullable=False)
    amount = Column(Float, nullable=False)
    purpose = Column(String, nullable=False)
    
    # Status
    status = Column(String, nullable=False)  # pending, held, released, refunded
    
    # Related milestone
    milestone_id = Column(String, ForeignKey("milestones.milestone_id"), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    held_at = Column(DateTime, nullable=True)
    released_at = Column(DateTime, nullable=True)
    refunded_at = Column(DateTime, nullable=True)
    
    # Blockchain reference
    blockchain_tx_hash = Column(String, nullable=True)
    
    # Relationships
    contract = relationship("Contract", back_populates="escrow_transactions")
    sender = relationship("User", foreign_keys=[from_user])
    recipient = relationship("User", foreign_keys=[to_user])
    milestone = relationship("Milestone")


class Dispute(Base):
    """Dispute database model"""
    __tablename__ = "disputes"
    
    id = Column(Integer, primary_key=True, index=True)
    dispute_id = Column(String, unique=True, index=True, nullable=False)
    contract_id = Column(String, ForeignKey("contracts.contract_id"), nullable=False)
    
    # Dispute details
    raised_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    reason = Column(String, nullable=False)
    details = Column(JSON, nullable=False)
    
    # Status
    status = Column(String, default="open")  # open, under_review, resolved, closed
    
    # Resolution
    resolution = Column(String, nullable=True)
    resolved_by = Column(String, nullable=True)  # user_id or 'system' or 'dao'
    resolution_outcome = Column(JSON, nullable=True)
    
    # Evidence
    evidence = Column(JSON, default=list)
    
    # Timestamps
    raised_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)
    
    # Blockchain reference
    blockchain_tx_hash = Column(String, nullable=True)
    
    # Relationships
    contract = relationship("Contract", backref="disputes")
    raiser = relationship("User", foreign_keys=[raised_by])
