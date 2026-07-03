"""
Milestone Smart Contract
Manages project milestones with progressive payments
"""

from typing import List, Dict, Any, Optional
from decimal import Decimal
from datetime import datetime
from enum import Enum

from .base_contract import BaseContract, ContractStatus, ContractEvent


class MilestoneStatus(Enum):
    """Milestone states"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REJECTED = "rejected"
    PAID = "paid"


class Milestone:
    """Individual milestone in a contract"""
    
    def __init__(
        self,
        milestone_id: str,
        title: str,
        description: str,
        amount: Decimal,
        deadline: Optional[datetime] = None,
        deliverables: List[str] = None
    ):
        self.milestone_id = milestone_id
        self.title = title
        self.description = description
        self.amount = Decimal(str(amount))
        self.deadline = deadline
        self.deliverables = deliverables or []
        
        self.status = MilestoneStatus.PENDING
        self.created_at = datetime.utcnow()
        self.started_at: Optional[datetime] = None
        self.submitted_at: Optional[datetime] = None
        self.approved_at: Optional[datetime] = None
        self.paid_at: Optional[datetime] = None
        
        self.submission_notes: Optional[str] = None
        self.approval_notes: Optional[str] = None
        self.rejection_reason: Optional[str] = None
    
    def start(self) -> bool:
        """Start working on milestone"""
        if self.status != MilestoneStatus.PENDING:
            return False
        
        self.status = MilestoneStatus.IN_PROGRESS
        self.started_at = datetime.utcnow()
        return True
    
    def submit(self, notes: str) -> bool:
        """Submit milestone for review"""
        if self.status != MilestoneStatus.IN_PROGRESS:
            return False
        
        self.status = MilestoneStatus.SUBMITTED
        self.submitted_at = datetime.utcnow()
        self.submission_notes = notes
        return True
    
    def approve(self, notes: Optional[str] = None) -> bool:
        """Approve milestone"""
        if self.status != MilestoneStatus.SUBMITTED:
            return False
        
        self.status = MilestoneStatus.APPROVED
        self.approved_at = datetime.utcnow()
        self.approval_notes = notes
        return True
    
    def reject(self, reason: str) -> bool:
        """Reject milestone"""
        if self.status != MilestoneStatus.SUBMITTED:
            return False
        
        self.status = MilestoneStatus.REJECTED
        self.rejection_reason = reason
        return True
    
    def mark_paid(self) -> bool:
        """Mark milestone as paid"""
        if self.status != MilestoneStatus.APPROVED:
            return False
        
        self.status = MilestoneStatus.PAID
        self.paid_at = datetime.utcnow()
        return True
    
    def is_overdue(self) -> bool:
        """Check if milestone is overdue"""
        if not self.deadline:
            return False
        
        if self.status in [MilestoneStatus.APPROVED, MilestoneStatus.PAID]:
            return False
        
        return datetime.utcnow() > self.deadline
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert milestone to dictionary"""
        return {
            "milestone_id": self.milestone_id,
            "title": self.title,
            "description": self.description,
            "amount": str(self.amount),
            "deadline": self.deadline.isoformat() if self.deadline else None,
            "deliverables": self.deliverables,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "submitted_at": self.submitted_at.isoformat() if self.submitted_at else None,
            "approved_at": self.approved_at.isoformat() if self.approved_at else None,
            "paid_at": self.paid_at.isoformat() if self.paid_at else None,
            "submission_notes": self.submission_notes,
            "approval_notes": self.approval_notes,
            "rejection_reason": self.rejection_reason,
            "is_overdue": self.is_overdue()
        }


class MilestoneContract(BaseContract):
    """
    Milestone-Based Smart Contract
    Manages progressive payments based on milestone completion
    """
    
    def __init__(
        self,
        contract_id: str,
        client_id: str,
        freelancer_id: str,
        description: str,
        terms: Dict[str, Any],
        milestones: List[Dict[str, Any]],
        deadline: Optional[datetime] = None
    ):
        # Calculate total amount from milestones
        total_amount = sum(Decimal(str(m['amount'])) for m in milestones)
        
        super().__init__(
            contract_id=contract_id,
            client_id=client_id,
            freelancer_id=freelancer_id,
            amount=total_amount,
            description=description,
            terms=terms,
            deadline=deadline
        )
        
        # Create milestone objects
        self.milestones: List[Milestone] = []
        for i, m_data in enumerate(milestones):
            milestone = Milestone(
                milestone_id=f"{contract_id}_M{i+1}",
                title=m_data['title'],
                description=m_data['description'],
                amount=Decimal(str(m_data['amount'])),
                deadline=m_data.get('deadline'),
                deliverables=m_data.get('deliverables', [])
            )
            self.milestones.append(milestone)
        
        self.current_milestone_index = 0
        self.total_paid = Decimal("0")
    
    def deposit_funds(self, amount: Decimal, depositor_id: str) -> bool:
        """Deposit funds into contract"""
        if depositor_id != self.client_id:
            return False
        
        if self.status != ContractStatus.DRAFT:
            return False
        
        deposit_amount = Decimal(str(amount))
        
        if deposit_amount < self.amount:
            return False
        
        self.balance = deposit_amount
        
        self._log_event(ContractEvent.PAYMENT_RECEIVED, {
            "amount": str(deposit_amount),
            "depositor": depositor_id
        })
        
        # Auto-activate if fully funded
        if self.balance >= self.amount:
            self.activate()
        
        return True
    
    def get_current_milestone(self) -> Optional[Milestone]:
        """Get the current active milestone"""
        if self.current_milestone_index >= len(self.milestones):
            return None
        
        return self.milestones[self.current_milestone_index]
    
    def start_milestone(self, milestone_id: str, user_id: str) -> bool:
        """Start working on a milestone"""
        if user_id != self.freelancer_id:
            return False
        
        milestone = self._find_milestone(milestone_id)
        if not milestone:
            return False
        
        if not milestone.start():
            return False
        
        self._log_event("milestone_started", {
            "milestone_id": milestone_id,
            "title": milestone.title,
            "freelancer": user_id
        })
        
        return True
    
    def submit_milestone(
        self,
        milestone_id: str,
        user_id: str,
        submission_notes: str
    ) -> bool:
        """Submit milestone for approval"""
        if user_id != self.freelancer_id:
            return False
        
        milestone = self._find_milestone(milestone_id)
        if not milestone:
            return False
        
        if not milestone.submit(submission_notes):
            return False
        
        self._log_event("milestone_submitted", {
            "milestone_id": milestone_id,
            "title": milestone.title,
            "submission_notes": submission_notes,
            "freelancer": user_id
        })
        
        return True
    
    def approve_milestone(
        self,
        milestone_id: str,
        user_id: str,
        approval_notes: Optional[str] = None
    ) -> bool:
        """Approve milestone and trigger payment"""
        if user_id != self.client_id:
            return False
        
        milestone = self._find_milestone(milestone_id)
        if not milestone:
            return False
        
        if not milestone.approve(approval_notes):
            return False
        
        # Process payment
        payment_success = self._process_milestone_payment(milestone)
        
        self._log_event(ContractEvent.MILESTONE_COMPLETED, {
            "milestone_id": milestone_id,
            "title": milestone.title,
            "amount": str(milestone.amount),
            "payment_processed": payment_success,
            "approver": user_id
        })
        
        # Move to next milestone
        self.current_milestone_index += 1
        
        # Complete contract if all milestones are done
        if self._all_milestones_completed():
            self.complete()
        
        return True
    
    def reject_milestone(
        self,
        milestone_id: str,
        user_id: str,
        rejection_reason: str
    ) -> bool:
        """Reject milestone with reason"""
        if user_id != self.client_id:
            return False
        
        milestone = self._find_milestone(milestone_id)
        if not milestone:
            return False
        
        if not milestone.reject(rejection_reason):
            return False
        
        self._log_event("milestone_rejected", {
            "milestone_id": milestone_id,
            "title": milestone.title,
            "rejection_reason": rejection_reason,
            "rejector": user_id
        })
        
        return True
    
    def _process_milestone_payment(self, milestone: Milestone) -> bool:
        """Process payment for completed milestone"""
        if milestone.amount > self.balance:
            return False
        
        self.balance -= milestone.amount
        self.total_paid += milestone.amount
        
        milestone.mark_paid()
        
        self._log_event(ContractEvent.PAYMENT_RELEASED, {
            "milestone_id": milestone.milestone_id,
            "amount": str(milestone.amount),
            "recipient": self.freelancer_id,
            "remaining_balance": str(self.balance)
        })
        
        return True
    
    def _find_milestone(self, milestone_id: str) -> Optional[Milestone]:
        """Find milestone by ID"""
        for milestone in self.milestones:
            if milestone.milestone_id == milestone_id:
                return milestone
        return None
    
    def _all_milestones_completed(self) -> bool:
        """Check if all milestones are completed"""
        return all(
            m.status == MilestoneStatus.PAID
            for m in self.milestones
        )
    
    def get_progress(self) -> Dict[str, Any]:
        """Get contract progress information"""
        completed = sum(1 for m in self.milestones if m.status == MilestoneStatus.PAID)
        total = len(self.milestones)
        
        return {
            "total_milestones": total,
            "completed_milestones": completed,
            "progress_percentage": (completed / total * 100) if total > 0 else 0,
            "total_amount": str(self.amount),
            "paid_amount": str(self.total_paid),
            "remaining_amount": str(self.balance),
            "current_milestone": self.get_current_milestone().to_dict() if self.get_current_milestone() else None
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert milestone contract to dictionary"""
        base_dict = super().to_dict()
        base_dict.update({
            "contract_type": "milestone",
            "milestones": [m.to_dict() for m in self.milestones],
            "current_milestone_index": self.current_milestone_index,
            "total_paid": str(self.total_paid),
            "progress": self.get_progress()
        })
        return base_dict
