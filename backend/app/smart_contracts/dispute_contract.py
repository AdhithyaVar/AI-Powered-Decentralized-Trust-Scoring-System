"""
Dispute Resolution Smart Contract
AI-powered automated dispute resolution system
"""

from typing import Dict, Any, Optional, List
from decimal import Decimal
from datetime import datetime
from enum import Enum

from .base_contract import BaseContract, ContractStatus, ContractEvent


class DisputeStatus(Enum):
    """Dispute resolution states"""
    OPEN = "open"
    UNDER_REVIEW = "under_review"
    EVIDENCE_COLLECTION = "evidence_collection"
    AI_ANALYSIS = "ai_analysis"
    HUMAN_REVIEW = "human_review"
    RESOLVED = "resolved"
    APPEALED = "appealed"
    CLOSED = "closed"


class DisputeResolution(Enum):
    """Possible dispute outcomes"""
    FAVOR_CLIENT = "favor_client"
    FAVOR_FREELANCER = "favor_freelancer"
    PARTIAL_REFUND = "partial_refund"
    SPLIT_AMOUNT = "split_amount"
    NO_FAULT = "no_fault"


class Evidence:
    """Evidence submitted for dispute"""
    
    def __init__(
        self,
        evidence_id: str,
        submitter_id: str,
        evidence_type: str,
        content: str,
        attachments: List[str] = None
    ):
        self.evidence_id = evidence_id
        self.submitter_id = submitter_id
        self.evidence_type = evidence_type
        self.content = content
        self.attachments = attachments or []
        self.submitted_at = datetime.utcnow()
        self.weight = 1.0  # AI-assigned weight
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert evidence to dictionary"""
        return {
            "evidence_id": self.evidence_id,
            "submitter_id": self.submitter_id,
            "evidence_type": self.evidence_type,
            "content": self.content,
            "attachments": self.attachments,
            "submitted_at": self.submitted_at.isoformat(),
            "weight": self.weight
        }


class DisputeContract(BaseContract):
    """
    Dispute Resolution Smart Contract
    Automated dispute handling with AI analysis
    """
    
    def __init__(
        self,
        contract_id: str,
        original_contract_id: str,
        client_id: str,
        freelancer_id: str,
        amount: Decimal,
        description: str,
        dispute_reason: str,
        raised_by: str
    ):
        super().__init__(
            contract_id=contract_id,
            client_id=client_id,
            freelancer_id=freelancer_id,
            amount=amount,
            description=description,
            terms={"original_contract": original_contract_id}
        )
        
        self.original_contract_id = original_contract_id
        self.dispute_reason = dispute_reason
        self.raised_by = raised_by
        
        self.dispute_status = DisputeStatus.OPEN
        self.resolution: Optional[DisputeResolution] = None
        self.resolution_details: Optional[Dict[str, Any]] = None
        
        self.evidence_list: List[Evidence] = []
        self.ai_analysis: Optional[Dict[str, Any]] = None
        self.human_review_notes: Optional[str] = None
        
        self.resolution_deadline = None
        self.resolved_at: Optional[datetime] = None
        self.appealed = False
        
        self._log_event(ContractEvent.DISPUTED, {
            "reason": dispute_reason,
            "raised_by": raised_by,
            "original_contract": original_contract_id
        })
    
    def submit_evidence(
        self,
        submitter_id: str,
        evidence_type: str,
        content: str,
        attachments: List[str] = None
    ) -> bool:
        """
        Submit evidence for the dispute
        
        Args:
            submitter_id: ID of submitter
            evidence_type: Type of evidence (communication, screenshot, document, etc.)
            content: Evidence content/description
            attachments: List of attachment URLs
            
        Returns:
            bool: Success status
        """
        if submitter_id not in [self.client_id, self.freelancer_id]:
            return False
        
        if self.dispute_status not in [DisputeStatus.OPEN, DisputeStatus.EVIDENCE_COLLECTION]:
            return False
        
        evidence_id = f"EV_{len(self.evidence_list) + 1}_{int(datetime.utcnow().timestamp())}"
        
        evidence = Evidence(
            evidence_id=evidence_id,
            submitter_id=submitter_id,
            evidence_type=evidence_type,
            content=content,
            attachments=attachments
        )
        
        self.evidence_list.append(evidence)
        
        self.dispute_status = DisputeStatus.EVIDENCE_COLLECTION
        
        self._log_event("evidence_submitted", {
            "evidence_id": evidence_id,
            "submitter": submitter_id,
            "type": evidence_type
        })
        
        return True
    
    def analyze_with_ai(self, ai_analysis_data: Dict[str, Any]) -> bool:
        """
        Perform AI analysis on dispute
        
        Args:
            ai_analysis_data: AI analysis results
            
        Returns:
            bool: Success status
        """
        if self.dispute_status not in [
            DisputeStatus.EVIDENCE_COLLECTION,
            DisputeStatus.OPEN
        ]:
            return False
        
        self.dispute_status = DisputeStatus.AI_ANALYSIS
        self.ai_analysis = {
            "timestamp": datetime.utcnow().isoformat(),
            "analysis": ai_analysis_data,
            "confidence": ai_analysis_data.get("confidence", 0.0),
            "recommendation": ai_analysis_data.get("recommendation")
        }
        
        self._log_event("ai_analysis_completed", {
            "confidence": self.ai_analysis["confidence"],
            "recommendation": self.ai_analysis["recommendation"]
        })
        
        # Auto-resolve if high confidence
        if self.ai_analysis["confidence"] > 0.85:
            return self._auto_resolve_from_ai()
        else:
            self.dispute_status = DisputeStatus.HUMAN_REVIEW
            return True
    
    def _auto_resolve_from_ai(self) -> bool:
        """Automatically resolve based on AI recommendation"""
        if not self.ai_analysis:
            return False
        
        recommendation = self.ai_analysis.get("recommendation")
        
        if recommendation == "favor_client":
            return self.resolve(
                resolution=DisputeResolution.FAVOR_CLIENT,
                resolver_id="AI_SYSTEM",
                notes="AI-automated resolution with high confidence"
            )
        elif recommendation == "favor_freelancer":
            return self.resolve(
                resolution=DisputeResolution.FAVOR_FREELANCER,
                resolver_id="AI_SYSTEM",
                notes="AI-automated resolution with high confidence"
            )
        elif recommendation == "split":
            return self.resolve(
                resolution=DisputeResolution.SPLIT_AMOUNT,
                resolver_id="AI_SYSTEM",
                split_percentage=0.5,
                notes="AI-automated split resolution"
            )
        
        return False
    
    def resolve(
        self,
        resolution: DisputeResolution,
        resolver_id: str,
        notes: Optional[str] = None,
        split_percentage: Optional[float] = None
    ) -> bool:
        """
        Resolve the dispute
        
        Args:
            resolution: Resolution decision
            resolver_id: ID of resolver
            notes: Resolution notes
            split_percentage: If split resolution, percentage to freelancer
            
        Returns:
            bool: Success status
        """
        if self.dispute_status == DisputeStatus.RESOLVED:
            return False
        
        self.resolution = resolution
        self.dispute_status = DisputeStatus.RESOLVED
        self.resolved_at = datetime.utcnow()
        
        # Calculate amounts based on resolution
        resolution_details = self._calculate_resolution_amounts(
            resolution,
            split_percentage
        )
        
        self.resolution_details = {
            "resolution": resolution.value,
            "resolver": resolver_id,
            "notes": notes,
            "amounts": resolution_details,
            "resolved_at": self.resolved_at.isoformat()
        }
        
        self._log_event(ContractEvent.RESOLVED, self.resolution_details)
        
        # Execute payments based on resolution
        self._execute_resolution_payments(resolution_details)
        
        return True
    
    def _calculate_resolution_amounts(
        self,
        resolution: DisputeResolution,
        split_percentage: Optional[float] = None
    ) -> Dict[str, str]:
        """Calculate payment amounts based on resolution"""
        if resolution == DisputeResolution.FAVOR_CLIENT:
            return {
                "client_refund": str(self.balance),
                "freelancer_payment": "0"
            }
        elif resolution == DisputeResolution.FAVOR_FREELANCER:
            return {
                "client_refund": "0",
                "freelancer_payment": str(self.balance)
            }
        elif resolution == DisputeResolution.SPLIT_AMOUNT:
            split = split_percentage or 0.5
            freelancer_amount = self.balance * Decimal(str(split))
            client_amount = self.balance - freelancer_amount
            return {
                "client_refund": str(client_amount),
                "freelancer_payment": str(freelancer_amount)
            }
        elif resolution == DisputeResolution.PARTIAL_REFUND:
            # Default 30% refund to client
            client_amount = self.balance * Decimal("0.3")
            freelancer_amount = self.balance - client_amount
            return {
                "client_refund": str(client_amount),
                "freelancer_payment": str(freelancer_amount)
            }
        else:  # NO_FAULT
            return {
                "client_refund": str(self.balance / 2),
                "freelancer_payment": str(self.balance / 2)
            }
    
    def _execute_resolution_payments(self, amounts: Dict[str, str]):
        """Execute payments based on resolution"""
        client_refund = Decimal(amounts["client_refund"])
        freelancer_payment = Decimal(amounts["freelancer_payment"])
        
        if client_refund > 0:
            self._log_event("refund_processed", {
                "amount": str(client_refund),
                "recipient": self.client_id
            })
        
        if freelancer_payment > 0:
            self._log_event(ContractEvent.PAYMENT_RELEASED, {
                "amount": str(freelancer_payment),
                "recipient": self.freelancer_id
            })
        
        self.balance = Decimal("0")
    
    def appeal(self, appealer_id: str, appeal_reason: str) -> bool:
        """
        Appeal the resolution
        
        Args:
            appealer_id: ID of appealer
            appeal_reason: Reason for appeal
            
        Returns:
            bool: Success status
        """
        if appealer_id not in [self.client_id, self.freelancer_id]:
            return False
        
        if self.dispute_status != DisputeStatus.RESOLVED:
            return False
        
        if self.appealed:
            return False
        
        self.appealed = True
        self.dispute_status = DisputeStatus.APPEALED
        
        self._log_event("dispute_appealed", {
            "appealer": appealer_id,
            "reason": appeal_reason
        })
        
        # Reset to human review
        self.dispute_status = DisputeStatus.HUMAN_REVIEW
        
        return True
    
    def close(self) -> bool:
        """Close the dispute permanently"""
        if self.dispute_status != DisputeStatus.RESOLVED:
            return False
        
        self.dispute_status = DisputeStatus.CLOSED
        self.status = ContractStatus.COMPLETED
        
        self._log_event("dispute_closed", {
            "final_resolution": self.resolution.value if self.resolution else None
        })
        
        return True
    
    def get_evidence_summary(self) -> Dict[str, Any]:
        """Get summary of submitted evidence"""
        client_evidence = [e for e in self.evidence_list if e.submitter_id == self.client_id]
        freelancer_evidence = [e for e in self.evidence_list if e.submitter_id == self.freelancer_id]
        
        return {
            "total_evidence": len(self.evidence_list),
            "client_evidence_count": len(client_evidence),
            "freelancer_evidence_count": len(freelancer_evidence),
            "evidence_types": list(set(e.evidence_type for e in self.evidence_list))
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert dispute contract to dictionary"""
        base_dict = super().to_dict()
        base_dict.update({
            "contract_type": "dispute",
            "original_contract_id": self.original_contract_id,
            "dispute_reason": self.dispute_reason,
            "raised_by": self.raised_by,
            "dispute_status": self.dispute_status.value,
            "resolution": self.resolution.value if self.resolution else None,
            "resolution_details": self.resolution_details,
            "evidence": [e.to_dict() for e in self.evidence_list],
            "evidence_summary": self.get_evidence_summary(),
            "ai_analysis": self.ai_analysis,
            "human_review_notes": self.human_review_notes,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "appealed": self.appealed
        })
        return base_dict
