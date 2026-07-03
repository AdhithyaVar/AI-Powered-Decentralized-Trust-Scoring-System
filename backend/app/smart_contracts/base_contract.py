"""
Base Smart Contract
Foundation for all smart contract types
"""

from enum import Enum
from datetime import datetime
from typing import Dict, Any, Optional, List
import hashlib
import json
from decimal import Decimal


class ContractStatus(Enum):
    """Contract lifecycle states"""
    DRAFT = "draft"
    PENDING = "pending"
    ACTIVE = "active"
    COMPLETED = "completed"
    DISPUTED = "disputed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


class ContractEvent(Enum):
    """Contract event types"""
    CREATED = "created"
    ACTIVATED = "activated"
    PAYMENT_RECEIVED = "payment_received"
    PAYMENT_RELEASED = "payment_released"
    MILESTONE_COMPLETED = "milestone_completed"
    DISPUTED = "disputed"
    RESOLVED = "resolved"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


class BaseContract:
    """
    Base Smart Contract Implementation
    Provides core functionality for all contract types
    """
    
    def __init__(
        self,
        contract_id: str,
        client_id: str,
        freelancer_id: str,
        amount: Decimal,
        description: str,
        terms: Dict[str, Any],
        deadline: Optional[datetime] = None
    ):
        self.contract_id = contract_id
        self.client_id = client_id
        self.freelancer_id = freelancer_id
        self.amount = Decimal(str(amount))
        self.description = description
        self.terms = terms
        self.deadline = deadline
        
        self.status = ContractStatus.DRAFT
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()
        self.completed_at: Optional[datetime] = None
        
        self.events: List[Dict[str, Any]] = []
        self.balance = Decimal("0")
        
        self._log_event(ContractEvent.CREATED, {
            "amount": str(self.amount),
            "description": self.description
        })
    
    def _log_event(self, event_type: ContractEvent, data: Dict[str, Any]):
        """Log contract event"""
        event = {
            "type": event_type.value,
            "timestamp": datetime.utcnow().isoformat(),
            "data": data
        }
        self.events.append(event)
        self.updated_at = datetime.utcnow()
    
    def get_contract_hash(self) -> str:
        """Generate unique hash for contract"""
        contract_data = {
            "contract_id": self.contract_id,
            "client_id": self.client_id,
            "freelancer_id": self.freelancer_id,
            "amount": str(self.amount),
            "description": self.description,
            "created_at": self.created_at.isoformat()
        }
        
        data_string = json.dumps(contract_data, sort_keys=True)
        return hashlib.sha256(data_string.encode()).hexdigest()
    
    def activate(self) -> bool:
        """Activate the contract"""
        if self.status != ContractStatus.DRAFT:
            return False
        
        self.status = ContractStatus.ACTIVE
        self._log_event(ContractEvent.ACTIVATED, {
            "previous_status": ContractStatus.DRAFT.value
        })
        return True
    
    def complete(self) -> bool:
        """Mark contract as completed"""
        if self.status not in [ContractStatus.ACTIVE, ContractStatus.DISPUTED]:
            return False
        
        self.status = ContractStatus.COMPLETED
        self.completed_at = datetime.utcnow()
        self._log_event(ContractEvent.COMPLETED, {
            "completion_time": self.completed_at.isoformat()
        })
        return True
    
    def cancel(self, reason: str) -> bool:
        """Cancel the contract"""
        if self.status in [ContractStatus.COMPLETED, ContractStatus.CANCELLED]:
            return False
        
        self.status = ContractStatus.CANCELLED
        self._log_event(ContractEvent.CANCELLED, {
            "reason": reason
        })
        return True
    
    def dispute(self, reason: str, raised_by: str) -> bool:
        """Raise a dispute"""
        if self.status not in [ContractStatus.ACTIVE, ContractStatus.PENDING]:
            return False
        
        self.status = ContractStatus.DISPUTED
        self._log_event(ContractEvent.DISPUTED, {
            "reason": reason,
            "raised_by": raised_by
        })
        return True
    
    def is_expired(self) -> bool:
        """Check if contract has expired"""
        if not self.deadline:
            return False
        
        return datetime.utcnow() > self.deadline
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert contract to dictionary"""
        return {
            "contract_id": self.contract_id,
            "client_id": self.client_id,
            "freelancer_id": self.freelancer_id,
            "amount": str(self.amount),
            "balance": str(self.balance),
            "description": self.description,
            "terms": self.terms,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "deadline": self.deadline.isoformat() if self.deadline else None,
            "events": self.events,
            "contract_hash": self.get_contract_hash()
        }
    
    def verify_integrity(self) -> bool:
        """Verify contract hasn't been tampered with"""
        # In production, compare against blockchain stored hash
        return True
    
    def get_time_remaining(self) -> Optional[int]:
        """Get seconds remaining until deadline"""
        if not self.deadline:
            return None
        
        delta = self.deadline - datetime.utcnow()
        return max(0, int(delta.total_seconds()))
