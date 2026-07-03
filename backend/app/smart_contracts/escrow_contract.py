"""
Escrow Smart Contract
Manages secure payment holding and release
"""

from typing import Optional, Dict, Any
from decimal import Decimal
from datetime import datetime

from .base_contract import BaseContract, ContractStatus, ContractEvent


class EscrowContract(BaseContract):
    """
    Escrow Smart Contract
    Holds funds securely until conditions are met
    """
    
    def __init__(
        self,
        contract_id: str,
        client_id: str,
        freelancer_id: str,
        amount: Decimal,
        description: str,
        terms: Dict[str, Any],
        deadline: Optional[datetime] = None,
        auto_release_days: int = 7
    ):
        super().__init__(
            contract_id=contract_id,
            client_id=client_id,
            freelancer_id=freelancer_id,
            amount=amount,
            description=description,
            terms=terms,
            deadline=deadline
        )
        
        self.auto_release_days = auto_release_days
        self.funded = False
        self.released = False
        self.refunded = False
        self.work_submitted = False
        self.work_submitted_at: Optional[datetime] = None
        
        # Payment tracking
        self.payments_made: list = []
        self.release_schedule: Optional[datetime] = None
    
    def deposit_funds(self, amount: Decimal, depositor_id: str) -> bool:
        """
        Deposit funds into escrow
        
        Args:
            amount: Amount to deposit
            depositor_id: ID of the depositor (should be client)
            
        Returns:
            bool: Success status
        """
        if depositor_id != self.client_id:
            return False
        
        if self.status != ContractStatus.DRAFT:
            return False
        
        deposit_amount = Decimal(str(amount))
        
        if deposit_amount < self.amount:
            return False
        
        self.balance = deposit_amount
        self.funded = True
        self.status = ContractStatus.PENDING
        
        self._log_event(ContractEvent.PAYMENT_RECEIVED, {
            "amount": str(deposit_amount),
            "depositor": depositor_id,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        # Auto-activate if fully funded
        if self.balance >= self.amount:
            self.activate()
        
        return True
    
    def submit_work(self, freelancer_id: str, submission_details: Dict[str, Any]) -> bool:
        """
        Freelancer submits completed work
        
        Args:
            freelancer_id: ID of freelancer
            submission_details: Details about submission
            
        Returns:
            bool: Success status
        """
        if freelancer_id != self.freelancer_id:
            return False
        
        if self.status != ContractStatus.ACTIVE:
            return False
        
        if self.work_submitted:
            return False
        
        self.work_submitted = True
        self.work_submitted_at = datetime.utcnow()
        
        # Calculate auto-release date
        from datetime import timedelta
        self.release_schedule = self.work_submitted_at + timedelta(days=self.auto_release_days)
        
        self._log_event("work_submitted", {
            "freelancer": freelancer_id,
            "submission_details": submission_details,
            "auto_release_date": self.release_schedule.isoformat()
        })
        
        return True
    
    def approve_and_release(self, approver_id: str, amount: Optional[Decimal] = None) -> bool:
        """
        Client approves work and releases payment
        
        Args:
            approver_id: ID of approver (should be client)
            amount: Optional partial amount to release
            
        Returns:
            bool: Success status
        """
        if approver_id != self.client_id:
            return False
        
        if self.status != ContractStatus.ACTIVE:
            return False
        
        if not self.work_submitted:
            return False
        
        release_amount = Decimal(str(amount)) if amount else self.balance
        
        if release_amount > self.balance:
            return False
        
        return self._release_payment(release_amount, "client_approved")
    
    def auto_release(self) -> bool:
        """
        Automatically release funds after deadline
        
        Returns:
            bool: Success status
        """
        if not self.work_submitted:
            return False
        
        if not self.release_schedule:
            return False
        
        if datetime.utcnow() < self.release_schedule:
            return False
        
        if self.balance <= 0:
            return False
        
        return self._release_payment(self.balance, "auto_released")
    
    def _release_payment(self, amount: Decimal, reason: str) -> bool:
        """
        Internal method to release payment
        
        Args:
            amount: Amount to release
            reason: Reason for release
            
        Returns:
            bool: Success status
        """
        if amount > self.balance:
            return False
        
        self.balance -= amount
        self.released = True
        
        payment_record = {
            "amount": str(amount),
            "recipient": self.freelancer_id,
            "reason": reason,
            "timestamp": datetime.utcnow().isoformat(),
            "remaining_balance": str(self.balance)
        }
        
        self.payments_made.append(payment_record)
        
        self._log_event(ContractEvent.PAYMENT_RELEASED, payment_record)
        
        # Complete contract if fully paid
        if self.balance == 0:
            self.complete()
        
        return True
    
    def refund_client(self, refund_amount: Optional[Decimal] = None) -> bool:
        """
        Refund funds to client (e.g., in case of cancellation)
        
        Args:
            refund_amount: Optional partial refund amount
            
        Returns:
            bool: Success status
        """
        if self.status not in [ContractStatus.CANCELLED, ContractStatus.DISPUTED]:
            return False
        
        amount = Decimal(str(refund_amount)) if refund_amount else self.balance
        
        if amount > self.balance:
            return False
        
        self.balance -= amount
        self.refunded = True
        
        self._log_event("refund_processed", {
            "amount": str(amount),
            "recipient": self.client_id,
            "remaining_balance": str(self.balance),
            "timestamp": datetime.utcnow().isoformat()
        })
        
        return True
    
    def check_auto_release(self) -> Dict[str, Any]:
        """
        Check if auto-release conditions are met
        
        Returns:
            dict: Status information
        """
        if not self.work_submitted or not self.release_schedule:
            return {
                "eligible": False,
                "reason": "Work not submitted"
            }
        
        time_remaining = (self.release_schedule - datetime.utcnow()).total_seconds()
        
        if time_remaining > 0:
            return {
                "eligible": False,
                "reason": "Waiting period not elapsed",
                "seconds_remaining": int(time_remaining),
                "release_date": self.release_schedule.isoformat()
            }
        
        return {
            "eligible": True,
            "amount": str(self.balance),
            "reason": "Auto-release conditions met"
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert escrow contract to dictionary"""
        base_dict = super().to_dict()
        base_dict.update({
            "contract_type": "escrow",
            "funded": self.funded,
            "released": self.released,
            "refunded": self.refunded,
            "work_submitted": self.work_submitted,
            "work_submitted_at": self.work_submitted_at.isoformat() if self.work_submitted_at else None,
            "auto_release_days": self.auto_release_days,
            "release_schedule": self.release_schedule.isoformat() if self.release_schedule else None,
            "payments_made": self.payments_made,
            "auto_release_status": self.check_auto_release()
        })
        return base_dict
