"""
Smart Contract Core
Base smart contract implementation with automated execution
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from enum import Enum
import hashlib
import json


class ContractStatus(Enum):
    """Contract status enumeration"""
    DRAFT = "draft"
    ACTIVE = "active"
    COMPLETED = "completed"
    DISPUTED = "disputed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


class ContractType(Enum):
    """Contract type enumeration"""
    FIXED_PRICE = "fixed_price"
    HOURLY = "hourly"
    MILESTONE_BASED = "milestone_based"
    RETAINER = "retainer"


class SmartContract:
    """
    Smart Contract implementation for freelance agreements
    Handles automated execution, validation, and enforcement
    """
    
    def __init__(
        self,
        contract_id: str,
        client_id: int,
        freelancer_id: int,
        project_id: int,
        contract_type: ContractType,
        total_amount: float,
        terms: Dict[str, Any],
        start_date: datetime,
        end_date: datetime
    ):
        self.contract_id = contract_id
        self.client_id = client_id
        self.freelancer_id = freelancer_id
        self.project_id = project_id
        self.contract_type = contract_type
        self.total_amount = total_amount
        self.terms = terms
        self.start_date = start_date
        self.end_date = end_date
        
        # Contract state
        self.status = ContractStatus.DRAFT
        self.created_at = datetime.utcnow()
        self.activated_at: Optional[datetime] = None
        self.completed_at: Optional[datetime] = None
        
        # Financial tracking
        self.escrow_amount = 0.0
        self.released_amount = 0.0
        self.pending_amount = 0.0
        
        # Milestones
        self.milestones: List[Dict] = []
        
        # Events log
        self.events: List[Dict] = []
        
        # Signatures
        self.client_signature: Optional[str] = None
        self.freelancer_signature: Optional[str] = None
        
        # Generate contract hash
        self.contract_hash = self._generate_hash()
    
    def _generate_hash(self) -> str:
        """Generate unique hash for contract"""
        contract_data = {
            'contract_id': self.contract_id,
            'client_id': self.client_id,
            'freelancer_id': self.freelancer_id,
            'project_id': self.project_id,
            'total_amount': self.total_amount,
            'start_date': self.start_date.isoformat(),
            'end_date': self.end_date.isoformat(),
            'terms': json.dumps(self.terms, sort_keys=True)
        }
        
        contract_string = json.dumps(contract_data, sort_keys=True)
        return hashlib.sha256(contract_string.encode()).hexdigest()
    
    def sign_by_client(self, signature: str) -> bool:
        """
        Client signs the contract
        
        Args:
            signature: Client's cryptographic signature
            
        Returns:
            True if signature is valid
        """
        if self.status != ContractStatus.DRAFT:
            raise ValueError("Can only sign contracts in DRAFT status")
        
        self.client_signature = signature
        self._add_event("client_signed", {"signature": signature})
        
        # If both parties signed, activate contract
        if self.freelancer_signature:
            self._activate_contract()
        
        return True
    
    def sign_by_freelancer(self, signature: str) -> bool:
        """
        Freelancer signs the contract
        
        Args:
            signature: Freelancer's cryptographic signature
            
        Returns:
            True if signature is valid
        """
        if self.status != ContractStatus.DRAFT:
            raise ValueError("Can only sign contracts in DRAFT status")
        
        self.freelancer_signature = signature
        self._add_event("freelancer_signed", {"signature": signature})
        
        # If both parties signed, activate contract
        if self.client_signature:
            self._activate_contract()
        
        return True
    
    def _activate_contract(self):
        """Activate contract after both signatures"""
        self.status = ContractStatus.ACTIVE
        self.activated_at = datetime.utcnow()
        self._add_event("contract_activated", {
            "activated_at": self.activated_at.isoformat()
        })
    
    def add_milestone(
        self,
        milestone_id: str,
        description: str,
        amount: float,
        due_date: datetime,
        deliverables: List[str]
    ) -> Dict:
        """
        Add milestone to contract
        
        Args:
            milestone_id: Unique milestone identifier
            description: Milestone description
            amount: Payment amount for milestone
            due_date: Milestone due date
            deliverables: List of deliverable items
            
        Returns:
            Milestone details
        """
        if self.status not in [ContractStatus.DRAFT, ContractStatus.ACTIVE]:
            raise ValueError("Can only add milestones to DRAFT or ACTIVE contracts")
        
        milestone = {
            'milestone_id': milestone_id,
            'description': description,
            'amount': amount,
            'due_date': due_date.isoformat(),
            'deliverables': deliverables,
            'status': 'pending',
            'submitted_at': None,
            'approved_at': None,
            'completed_at': None,
            'submission_details': None
        }
        
        self.milestones.append(milestone)
        self.pending_amount += amount
        
        self._add_event("milestone_added", {
            "milestone_id": milestone_id,
            "amount": amount
        })
        
        return milestone
    
    def submit_milestone(
        self,
        milestone_id: str,
        submission_details: Dict[str, Any]
    ) -> bool:
        """
        Freelancer submits milestone completion
        
        Args:
            milestone_id: Milestone identifier
            submission_details: Submission data and deliverables
            
        Returns:
            True if submission successful
        """
        milestone = self._get_milestone(milestone_id)
        
        if milestone['status'] != 'pending':
            raise ValueError(f"Milestone {milestone_id} is not in pending status")
        
        milestone['status'] = 'submitted'
        milestone['submitted_at'] = datetime.utcnow().isoformat()
        milestone['submission_details'] = submission_details
        
        self._add_event("milestone_submitted", {
            "milestone_id": milestone_id,
            "submitted_at": milestone['submitted_at']
        })
        
        return True
    
    def approve_milestone(
        self,
        milestone_id: str,
        approved_by: int,
        feedback: Optional[str] = None
    ) -> Dict:
        """
        Client approves milestone and triggers payment
        
        Args:
            milestone_id: Milestone identifier
            approved_by: User ID of approver (should be client)
            feedback: Optional feedback
            
        Returns:
            Payment details
        """
        if approved_by != self.client_id:
            raise ValueError("Only client can approve milestones")
        
        milestone = self._get_milestone(milestone_id)
        
        if milestone['status'] != 'submitted':
            raise ValueError(f"Milestone {milestone_id} must be submitted before approval")
        
        milestone['status'] = 'approved'
        milestone['approved_at'] = datetime.utcnow().isoformat()
        milestone['feedback'] = feedback
        
        # Trigger automatic payment release
        payment = self._release_milestone_payment(milestone)
        
        self._add_event("milestone_approved", {
            "milestone_id": milestone_id,
            "amount": milestone['amount'],
            "approved_at": milestone['approved_at']
        })
        
        # Check if all milestones completed
        if self._all_milestones_completed():
            self._complete_contract()
        
        return payment
    
    def reject_milestone(
        self,
        milestone_id: str,
        rejected_by: int,
        reason: str
    ) -> bool:
        """
        Client rejects milestone submission
        
        Args:
            milestone_id: Milestone identifier
            rejected_by: User ID of rejector (should be client)
            reason: Rejection reason
            
        Returns:
            True if rejection successful
        """
        if rejected_by != self.client_id:
            raise ValueError("Only client can reject milestones")
        
        milestone = self._get_milestone(milestone_id)
        
        if milestone['status'] != 'submitted':
            raise ValueError(f"Milestone {milestone_id} must be submitted before rejection")
        
        milestone['status'] = 'rejected'
        milestone['rejected_at'] = datetime.utcnow().isoformat()
        milestone['rejection_reason'] = reason
        
        self._add_event("milestone_rejected", {
            "milestone_id": milestone_id,
            "reason": reason
        })
        
        return True
    
    def _release_milestone_payment(self, milestone: Dict) -> Dict:
        """
        Release payment for approved milestone
        
        Args:
            milestone: Milestone data
            
        Returns:
            Payment transaction details
        """
        amount = milestone['amount']
        
        # Update financial tracking
        self.released_amount += amount
        self.pending_amount -= amount
        self.escrow_amount -= amount
        
        payment = {
            'transaction_id': f"TXN_{self.contract_id}_{milestone['milestone_id']}",
            'from': self.client_id,
            'to': self.freelancer_id,
            'amount': amount,
            'milestone_id': milestone['milestone_id'],
            'timestamp': datetime.utcnow().isoformat(),
            'status': 'completed'
        }
        
        milestone['payment'] = payment
        milestone['completed_at'] = datetime.utcnow().isoformat()
        
        self._add_event("payment_released", {
            "transaction_id": payment['transaction_id'],
            "amount": amount,
            "milestone_id": milestone['milestone_id']
        })
        
        return payment
    
    def deposit_to_escrow(self, amount: float) -> bool:
        """
        Client deposits funds to escrow
        
        Args:
            amount: Amount to deposit
            
        Returns:
            True if deposit successful
        """
        if self.status != ContractStatus.ACTIVE:
            raise ValueError("Contract must be ACTIVE to deposit to escrow")
        
        self.escrow_amount += amount
        
        self._add_event("escrow_deposit", {
            "amount": amount,
            "new_balance": self.escrow_amount
        })
        
        return True
    
    def raise_dispute(self, raised_by: int, reason: str, details: Dict) -> bool:
        """
        Raise dispute on contract
        
        Args:
            raised_by: User ID raising dispute
            reason: Dispute reason
            details: Detailed information
            
        Returns:
            True if dispute raised successfully
        """
        if raised_by not in [self.client_id, self.freelancer_id]:
            raise ValueError("Only contract parties can raise disputes")
        
        if self.status == ContractStatus.DISPUTED:
            raise ValueError("Contract already in dispute")
        
        self.status = ContractStatus.DISPUTED
        
        self._add_event("dispute_raised", {
            "raised_by": raised_by,
            "reason": reason,
            "details": details
        })
        
        return True
    
    def resolve_dispute(
        self,
        resolution: str,
        resolved_by: str,
        outcome: Dict
    ) -> bool:
        """
        Resolve contract dispute
        
        Args:
            resolution: Resolution decision
            resolved_by: Arbitrator/DAO identifier
            outcome: Resolution outcome details
            
        Returns:
            True if resolution successful
        """
        if self.status != ContractStatus.DISPUTED:
            raise ValueError("Contract is not in disputed status")
        
        # Apply resolution outcome
        if outcome.get('refund_amount'):
            self._process_refund(outcome['refund_amount'])
        
        if outcome.get('payment_to_freelancer'):
            self._process_payment_to_freelancer(outcome['payment_to_freelancer'])
        
        # Update contract status based on resolution
        if outcome.get('cancel_contract'):
            self.status = ContractStatus.CANCELLED
        else:
            self.status = ContractStatus.ACTIVE
        
        self._add_event("dispute_resolved", {
            "resolution": resolution,
            "resolved_by": resolved_by,
            "outcome": outcome
        })
        
        return True
    
    def cancel_contract(self, cancelled_by: int, reason: str) -> bool:
        """
        Cancel contract (mutual agreement or breach)
        
        Args:
            cancelled_by: User ID cancelling contract
            reason: Cancellation reason
            
        Returns:
            True if cancellation successful
        """
        if self.status not in [ContractStatus.DRAFT, ContractStatus.ACTIVE]:
            raise ValueError("Can only cancel DRAFT or ACTIVE contracts")
        
        # Handle escrow refund if applicable
        if self.escrow_amount > 0:
            self._process_refund(self.escrow_amount)
        
        self.status = ContractStatus.CANCELLED
        
        self._add_event("contract_cancelled", {
            "cancelled_by": cancelled_by,
            "reason": reason,
            "escrow_refunded": self.escrow_amount
        })
        
        return True
    
    def _complete_contract(self):
        """Mark contract as completed"""
        self.status = ContractStatus.COMPLETED
        self.completed_at = datetime.utcnow()
        
        self._add_event("contract_completed", {
            "completed_at": self.completed_at.isoformat(),
            "total_released": self.released_amount
        })
    
    def _all_milestones_completed(self) -> bool:
        """Check if all milestones are completed"""
        if not self.milestones:
            return False
        
        return all(
            m['status'] in ['approved', 'completed']
            for m in self.milestones
        )
    
    def _get_milestone(self, milestone_id: str) -> Dict:
        """Get milestone by ID"""
        for milestone in self.milestones:
            if milestone['milestone_id'] == milestone_id:
                return milestone
        raise ValueError(f"Milestone {milestone_id} not found")
    
    def _process_refund(self, amount: float):
        """Process refund to client"""
        self.escrow_amount -= amount
        self._add_event("refund_processed", {
            "amount": amount,
            "to": self.client_id
        })
    
    def _process_payment_to_freelancer(self, amount: float):
        """Process payment to freelancer"""
        self.escrow_amount -= amount
        self.released_amount += amount
        self._add_event("payment_processed", {
            "amount": amount,
            "to": self.freelancer_id
        })
    
    def _add_event(self, event_type: str, data: Dict):
        """Add event to contract log"""
        event = {
            'event_type': event_type,
            'timestamp': datetime.utcnow().isoformat(),
            'data': data
        }
        self.events.append(event)
    
    def check_expiration(self) -> bool:
        """Check if contract has expired"""
        if self.status == ContractStatus.ACTIVE and datetime.utcnow() > self.end_date:
            self.status = ContractStatus.EXPIRED
            self._add_event("contract_expired", {
                "end_date": self.end_date.isoformat()
            })
            return True
        return False
    
    def get_contract_summary(self) -> Dict:
        """Get contract summary"""
        return {
            'contract_id': self.contract_id,
            'contract_hash': self.contract_hash,
            'client_id': self.client_id,
            'freelancer_id': self.freelancer_id,
            'project_id': self.project_id,
            'contract_type': self.contract_type.value,
            'status': self.status.value,
            'total_amount': self.total_amount,
            'escrow_amount': self.escrow_amount,
            'released_amount': self.released_amount,
            'pending_amount': self.pending_amount,
            'start_date': self.start_date.isoformat(),
            'end_date': self.end_date.isoformat(),
            'created_at': self.created_at.isoformat(),
            'activated_at': self.activated_at.isoformat() if self.activated_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'milestones_count': len(self.milestones),
            'milestones_completed': sum(1 for m in self.milestones if m['status'] == 'approved'),
            'is_signed': bool(self.client_signature and self.freelancer_signature),
            'event_count': len(self.events)
        }
    
    def to_dict(self) -> Dict:
        """Convert contract to dictionary"""
        return {
            **self.get_contract_summary(),
            'terms': self.terms,
            'milestones': self.milestones,
            'events': self.events,
            'client_signature': self.client_signature,
            'freelancer_signature': self.freelancer_signature
        }
