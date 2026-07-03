"""
Escrow Service
Manages fund holding and automated release for smart contracts
"""

from datetime import datetime
from typing import Dict, List, Optional
from enum import Enum
import uuid


class EscrowStatus(Enum):
    """Escrow transaction status"""
    PENDING = "pending"
    HELD = "held"
    RELEASED = "released"
    REFUNDED = "refunded"
    DISPUTED = "disputed"


class EscrowTransaction:
    """Individual escrow transaction"""
    
    def __init__(
        self,
        transaction_id: str,
        contract_id: str,
        from_user: int,
        to_user: int,
        amount: float,
        purpose: str
    ):
        self.transaction_id = transaction_id
        self.contract_id = contract_id
        self.from_user = from_user
        self.to_user = to_user
        self.amount = amount
        self.purpose = purpose
        self.status = EscrowStatus.PENDING
        self.created_at = datetime.utcnow()
        self.held_at: Optional[datetime] = None
        self.released_at: Optional[datetime] = None
        self.refunded_at: Optional[datetime] = None
    
    def hold(self) -> bool:
        """Move funds to held status"""
        if self.status != EscrowStatus.PENDING:
            raise ValueError("Can only hold pending transactions")
        
        self.status = EscrowStatus.HELD
        self.held_at = datetime.utcnow()
        return True
    
    def release(self) -> bool:
        """Release funds to recipient"""
        if self.status != EscrowStatus.HELD:
            raise ValueError("Can only release held transactions")
        
        self.status = EscrowStatus.RELEASED
        self.released_at = datetime.utcnow()
        return True
    
    def refund(self) -> bool:
        """Refund to sender"""
        if self.status != EscrowStatus.HELD:
            raise ValueError("Can only refund held transactions")
        
        self.status = EscrowStatus.REFUNDED
        self.refunded_at = datetime.utcnow()
        return True
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            'transaction_id': self.transaction_id,
            'contract_id': self.contract_id,
            'from_user': self.from_user,
            'to_user': self.to_user,
            'amount': self.amount,
            'purpose': self.purpose,
            'status': self.status.value,
            'created_at': self.created_at.isoformat(),
            'held_at': self.held_at.isoformat() if self.held_at else None,
            'released_at': self.released_at.isoformat() if self.released_at else None,
            'refunded_at': self.refunded_at.isoformat() if self.refunded_at else None
        }


class EscrowService:
    """
    Escrow service for managing contract payments
    Handles automated fund holding and release
    """
    
    def __init__(self):
        self.transactions: Dict[str, EscrowTransaction] = {}
        self.contract_balances: Dict[str, float] = {}
    
    def create_escrow(
        self,
        contract_id: str,
        from_user: int,
        to_user: int,
        amount: float,
        purpose: str = "milestone_payment"
    ) -> EscrowTransaction:
        """
        Create new escrow transaction
        
        Args:
            contract_id: Contract identifier
            from_user: Sender user ID
            to_user: Recipient user ID
            amount: Escrow amount
            purpose: Purpose description
            
        Returns:
            EscrowTransaction object
        """
        transaction_id = f"ESC_{uuid.uuid4().hex[:12].upper()}"
        
        transaction = EscrowTransaction(
            transaction_id=transaction_id,
            contract_id=contract_id,
            from_user=from_user,
            to_user=to_user,
            amount=amount,
            purpose=purpose
        )
        
        self.transactions[transaction_id] = transaction
        return transaction
    
    def deposit_to_escrow(
        self,
        contract_id: str,
        from_user: int,
        amount: float,
        purpose: str = "contract_deposit"
    ) -> EscrowTransaction:
        """
        Deposit funds to contract escrow
        
        Args:
            contract_id: Contract identifier
            from_user: Depositor user ID
            amount: Deposit amount
            purpose: Deposit purpose
            
        Returns:
            EscrowTransaction object
        """
        # In real implementation, this would interact with payment gateway
        transaction = self.create_escrow(
            contract_id=contract_id,
            from_user=from_user,
            to_user=0,  # Escrow account
            amount=amount,
            purpose=purpose
        )
        
        # Hold the funds immediately
        transaction.hold()
        
        # Update contract balance
        if contract_id not in self.contract_balances:
            self.contract_balances[contract_id] = 0.0
        self.contract_balances[contract_id] += amount
        
        return transaction
    
    def release_payment(
        self,
        contract_id: str,
        to_user: int,
        amount: float,
        milestone_id: Optional[str] = None
    ) -> EscrowTransaction:
        """
        Release payment from escrow to freelancer
        
        Args:
            contract_id: Contract identifier
            to_user: Recipient user ID (freelancer)
            amount: Amount to release
            milestone_id: Associated milestone ID
            
        Returns:
            EscrowTransaction object
        """
        # Check sufficient balance
        if contract_id not in self.contract_balances:
            raise ValueError(f"No escrow balance for contract {contract_id}")
        
        if self.contract_balances[contract_id] < amount:
            raise ValueError(
                f"Insufficient escrow balance. Available: {self.contract_balances[contract_id]}, "
                f"Requested: {amount}"
            )
        
        # Create release transaction
        purpose = f"milestone_payment_{milestone_id}" if milestone_id else "payment"
        transaction = self.create_escrow(
            contract_id=contract_id,
            from_user=0,  # Escrow account
            to_user=to_user,
            amount=amount,
            purpose=purpose
        )
        
        # Process release
        transaction.hold()
        transaction.release()
        
        # Update contract balance
        self.contract_balances[contract_id] -= amount
        
        return transaction
    
    def refund_to_client(
        self,
        contract_id: str,
        to_user: int,
        amount: float,
        reason: str = "contract_cancellation"
    ) -> EscrowTransaction:
        """
        Refund escrow funds to client
        
        Args:
            contract_id: Contract identifier
            to_user: Recipient user ID (client)
            amount: Amount to refund
            reason: Refund reason
            
        Returns:
            EscrowTransaction object
        """
        # Check sufficient balance
        if contract_id not in self.contract_balances:
            raise ValueError(f"No escrow balance for contract {contract_id}")
        
        if self.contract_balances[contract_id] < amount:
            raise ValueError("Insufficient escrow balance for refund")
        
        # Create refund transaction
        transaction = self.create_escrow(
            contract_id=contract_id,
            from_user=0,  # Escrow account
            to_user=to_user,
            amount=amount,
            purpose=f"refund_{reason}"
        )
        
        # Process refund
        transaction.hold()
        transaction.refund()
        
        # Update contract balance
        self.contract_balances[contract_id] -= amount
        
        return transaction
    
    def get_contract_balance(self, contract_id: str) -> float:
        """Get escrow balance for contract"""
        return self.contract_balances.get(contract_id, 0.0)
    
    def get_contract_transactions(self, contract_id: str) -> List[Dict]:
        """Get all transactions for a contract"""
        return [
            txn.to_dict()
            for txn in self.transactions.values()
            if txn.contract_id == contract_id
        ]
    
    def get_transaction(self, transaction_id: str) -> Optional[EscrowTransaction]:
        """Get transaction by ID"""
        return self.transactions.get(transaction_id)
    
    def get_user_pending_escrows(self, user_id: int) -> List[Dict]:
        """Get pending escrow transactions for user"""
        return [
            txn.to_dict()
            for txn in self.transactions.values()
            if (txn.from_user == user_id or txn.to_user == user_id)
            and txn.status == EscrowStatus.HELD
        ]
    
    def split_payment(
        self,
        contract_id: str,
        total_amount: float,
        splits: List[Dict[str, any]]
    ) -> List[EscrowTransaction]:
        """
        Split payment among multiple recipients
        
        Args:
            contract_id: Contract identifier
            total_amount: Total amount to split
            splits: List of {'user_id': int, 'percentage': float}
            
        Returns:
            List of EscrowTransaction objects
        """
        # Validate splits
        total_percentage = sum(split['percentage'] for split in splits)
        if abs(total_percentage - 100.0) > 0.01:
            raise ValueError("Split percentages must sum to 100")
        
        transactions = []
        for split in splits:
            amount = (total_amount * split['percentage']) / 100.0
            txn = self.release_payment(
                contract_id=contract_id,
                to_user=split['user_id'],
                amount=amount
            )
            transactions.append(txn)
        
        return transactions
    
    def get_escrow_summary(self) -> Dict:
        """Get overall escrow summary"""
        total_held = sum(
            txn.amount for txn in self.transactions.values()
            if txn.status == EscrowStatus.HELD
        )
        
        total_released = sum(
            txn.amount for txn in self.transactions.values()
            if txn.status == EscrowStatus.RELEASED
        )
        
        total_refunded = sum(
            txn.amount for txn in self.transactions.values()
            if txn.status == EscrowStatus.REFUNDED
        )
        
        return {
            'total_transactions': len(self.transactions),
            'total_held': total_held,
            'total_released': total_released,
            'total_refunded': total_refunded,
            'active_contracts': len(self.contract_balances),
            'total_contract_balances': sum(self.contract_balances.values())
        }
