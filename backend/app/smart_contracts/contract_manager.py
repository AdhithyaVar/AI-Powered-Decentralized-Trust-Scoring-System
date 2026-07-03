"""
Contract Manager
Orchestrates all smart contract operations and integrates with blockchain
"""

from typing import Dict, Any, Optional, List
from decimal import Decimal
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from .base_contract import BaseContract, ContractStatus
from .escrow_contract import EscrowContract
from .milestone_contract import MilestoneContract
from .dispute_contract import DisputeContract, DisputeResolution
from ..blockchain.blockchain_service import BlockchainService
from ..models.project import Project


class ContractManager:
    """
    Smart Contract Manager
    Handles contract lifecycle and blockchain integration
    """
    
    def __init__(self, db: Session, blockchain_service: Optional[BlockchainService] = None):
        self.db = db
        self.blockchain = blockchain_service
        self.active_contracts: Dict[str, BaseContract] = {}
    
    def create_escrow_contract(
        self,
        project_id: str,
        client_id: str,
        freelancer_id: str,
        amount: Decimal,
        description: str,
        terms: Dict[str, Any],
        deadline: Optional[datetime] = None,
        auto_release_days: int = 7
    ) -> EscrowContract:
        """
        Create a new escrow contract
        
        Args:
            project_id: Project ID
            client_id: Client user ID
            freelancer_id: Freelancer user ID
            amount: Contract amount
            description: Contract description
            terms: Contract terms and conditions
            deadline: Optional deadline
            auto_release_days: Days before auto-release
            
        Returns:
            EscrowContract: Created contract
        """
        contract_id = f"ESC_{project_id}_{int(datetime.utcnow().timestamp())}"
        
        contract = EscrowContract(
            contract_id=contract_id,
            client_id=client_id,
            freelancer_id=freelancer_id,
            amount=amount,
            description=description,
            terms=terms,
            deadline=deadline,
            auto_release_days=auto_release_days
        )
        
        self.active_contracts[contract_id] = contract
        
        # Record on blockchain
        if self.blockchain:
            self._record_on_blockchain(contract, "contract_created")
        
        return contract
    
    def create_milestone_contract(
        self,
        project_id: str,
        client_id: str,
        freelancer_id: str,
        description: str,
        terms: Dict[str, Any],
        milestones: List[Dict[str, Any]],
        deadline: Optional[datetime] = None
    ) -> MilestoneContract:
        """
        Create a new milestone-based contract
        
        Args:
            project_id: Project ID
            client_id: Client user ID
            freelancer_id: Freelancer user ID
            description: Contract description
            terms: Contract terms
            milestones: List of milestone definitions
            deadline: Optional overall deadline
            
        Returns:
            MilestoneContract: Created contract
        """
        contract_id = f"MST_{project_id}_{int(datetime.utcnow().timestamp())}"
        
        contract = MilestoneContract(
            contract_id=contract_id,
            client_id=client_id,
            freelancer_id=freelancer_id,
            description=description,
            terms=terms,
            milestones=milestones,
            deadline=deadline
        )
        
        self.active_contracts[contract_id] = contract
        
        # Record on blockchain
        if self.blockchain:
            self._record_on_blockchain(contract, "milestone_contract_created")
        
        return contract
    
    def create_dispute_contract(
        self,
        original_contract_id: str,
        dispute_reason: str,
        raised_by: str
    ) -> Optional[DisputeContract]:
        """
        Create a dispute contract for an existing contract
        
        Args:
            original_contract_id: ID of disputed contract
            dispute_reason: Reason for dispute
            raised_by: User who raised dispute
            
        Returns:
            DisputeContract: Created dispute contract or None
        """
        # Get original contract
        original = self.active_contracts.get(original_contract_id)
        if not original:
            return None
        
        # Create dispute contract
        dispute_id = f"DSP_{original_contract_id}_{int(datetime.utcnow().timestamp())}"
        
        dispute = DisputeContract(
            contract_id=dispute_id,
            original_contract_id=original_contract_id,
            client_id=original.client_id,
            freelancer_id=original.freelancer_id,
            amount=original.balance,
            description=f"Dispute for {original_contract_id}",
            dispute_reason=dispute_reason,
            raised_by=raised_by
        )
        
        # Mark original contract as disputed
        original.dispute(dispute_reason, raised_by)
        
        self.active_contracts[dispute_id] = dispute
        
        # Record on blockchain
        if self.blockchain:
            self._record_on_blockchain(dispute, "dispute_created")
        
        return dispute
    
    def process_auto_releases(self) -> List[Dict[str, Any]]:
        """
        Check and process auto-release for eligible contracts
        
        Returns:
            list: List of processed auto-releases
        """
        processed = []
        
        for contract_id, contract in self.active_contracts.items():
            if isinstance(contract, EscrowContract):
                if contract.status == ContractStatus.ACTIVE:
                    auto_release_status = contract.check_auto_release()
                    
                    if auto_release_status.get("eligible"):
                        success = contract.auto_release()
                        
                        if success:
                            processed.append({
                                "contract_id": contract_id,
                                "amount": str(contract.amount),
                                "timestamp": datetime.utcnow().isoformat()
                            })
                            
                            # Record on blockchain
                            if self.blockchain:
                                self._record_on_blockchain(contract, "auto_release_executed")
        
        return processed
    
    def analyze_dispute_with_ai(
        self,
        dispute_id: str,
        trust_scores: Dict[str, float],
        project_history: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Analyze dispute using AI and historical data
        
        Args:
            dispute_id: Dispute contract ID
            trust_scores: Trust scores of both parties
            project_history: Project completion history
            
        Returns:
            dict: AI analysis results
        """
        dispute = self.active_contracts.get(dispute_id)
        if not isinstance(dispute, DisputeContract):
            return None
        
        # Perform AI analysis
        analysis = self._ai_dispute_analysis(
            dispute,
            trust_scores,
            project_history
        )
        
        # Update dispute with analysis
        dispute.analyze_with_ai(analysis)
        
        # Record on blockchain
        if self.blockchain:
            self._record_on_blockchain(dispute, "ai_analysis_completed")
        
        return analysis
    
    def _ai_dispute_analysis(
        self,
        dispute: DisputeContract,
        trust_scores: Dict[str, float],
        project_history: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Internal AI dispute analysis logic
        
        Args:
            dispute: Dispute contract
            trust_scores: Trust scores
            project_history: Project history
            
        Returns:
            dict: Analysis results
        """
        # Calculate confidence scores
        client_trust = trust_scores.get("client", 50.0)
        freelancer_trust = trust_scores.get("freelancer", 50.0)
        
        # Analyze evidence
        evidence_summary = dispute.get_evidence_summary()
        client_evidence = evidence_summary["client_evidence_count"]
        freelancer_evidence = evidence_summary["freelancer_evidence_count"]
        
        # Calculate trust differential
        trust_diff = freelancer_trust - client_trust
        
        # Analyze project history
        client_disputes = project_history.get("client_disputes", 0)
        freelancer_disputes = project_history.get("freelancer_disputes", 0)
        
        # Decision logic
        confidence = 0.0
        recommendation = None
        reasoning = []
        
        # Factor 1: Trust scores (40% weight)
        if abs(trust_diff) > 20:
            confidence += 0.4
            if trust_diff > 0:
                recommendation = "favor_freelancer"
                reasoning.append(f"Freelancer has significantly higher trust score ({freelancer_trust:.1f} vs {client_trust:.1f})")
            else:
                recommendation = "favor_client"
                reasoning.append(f"Client has significantly higher trust score ({client_trust:.1f} vs {freelancer_trust:.1f})")
        
        # Factor 2: Evidence quantity (30% weight)
        evidence_diff = abs(client_evidence - freelancer_evidence)
        if evidence_diff > 2:
            confidence += 0.3
            if client_evidence > freelancer_evidence:
                recommendation = "favor_client"
                reasoning.append(f"Client provided substantially more evidence ({client_evidence} vs {freelancer_evidence})")
            else:
                recommendation = "favor_freelancer"
                reasoning.append(f"Freelancer provided substantially more evidence ({freelancer_evidence} vs {client_evidence})")
        
        # Factor 3: Dispute history (30% weight)
        dispute_diff = client_disputes - freelancer_disputes
        if abs(dispute_diff) > 1:
            confidence += 0.3
            if client_disputes > freelancer_disputes:
                recommendation = "favor_freelancer"
                reasoning.append(f"Client has higher dispute history ({client_disputes} vs {freelancer_disputes})")
            else:
                recommendation = "favor_client"
                reasoning.append(f"Freelancer has higher dispute history ({freelancer_disputes} vs {client_disputes})")
        
        # If no clear winner, recommend split
        if confidence < 0.5 or not recommendation:
            recommendation = "split"
            confidence = 0.6
            reasoning.append("No clear fault determined, recommending 50/50 split")
        
        return {
            "confidence": confidence,
            "recommendation": recommendation,
            "reasoning": reasoning,
            "factors": {
                "trust_scores": {
                    "client": client_trust,
                    "freelancer": freelancer_trust,
                    "differential": trust_diff
                },
                "evidence": evidence_summary,
                "dispute_history": {
                    "client": client_disputes,
                    "freelancer": freelancer_disputes
                }
            }
        }
    
    def get_contract(self, contract_id: str) -> Optional[BaseContract]:
        """Get contract by ID"""
        return self.active_contracts.get(contract_id)
    
    def get_user_contracts(
        self,
        user_id: str,
        status: Optional[ContractStatus] = None
    ) -> List[BaseContract]:
        """
        Get all contracts for a user
        
        Args:
            user_id: User ID
            status: Optional status filter
            
        Returns:
            list: List of contracts
        """
        contracts = []
        
        for contract in self.active_contracts.values():
            if user_id in [contract.client_id, contract.freelancer_id]:
                if status is None or contract.status == status:
                    contracts.append(contract)
        
        return contracts
    
    def get_all_contracts(
        self,
        status: Optional[ContractStatus] = None
    ) -> List[BaseContract]:
        """
        H-2 Fix: Return all active contracts, with optional status filter.
        Used by GET /api/contracts when no user_id is supplied.
        """
        if status is None:
            return list(self.active_contracts.values())
        return [
            c for c in self.active_contracts.values()
            if c.status == status
        ]

    def _record_on_blockchain(self, contract: BaseContract, event_type: str):
        """Record contract event on blockchain"""
        if not self.blockchain:
            return
        
        data = {
            "contract_id": contract.contract_id,
            "event_type": event_type,
            "contract_hash": contract.get_contract_hash(),
            "status": contract.status.value,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # Add to blockchain
        self.blockchain.add_contract_record(
            contract_id=contract.contract_id,
            data=data
        )
    
    def get_contract_stats(self) -> Dict[str, Any]:
        """Get statistics about all contracts"""
        total = len(self.active_contracts)
        
        by_type = {
            "escrow": 0,
            "milestone": 0,
            "dispute": 0
        }
        
        by_status = {}
        
        total_value = Decimal("0")
        
        for contract in self.active_contracts.values():
            # Count by type
            if isinstance(contract, EscrowContract):
                by_type["escrow"] += 1
            elif isinstance(contract, MilestoneContract):
                by_type["milestone"] += 1
            elif isinstance(contract, DisputeContract):
                by_type["dispute"] += 1
            
            # Count by status
            status = contract.status.value
            by_status[status] = by_status.get(status, 0) + 1
            
            # Sum total value
            total_value += contract.amount
        
        return {
            "total_contracts": total,
            "by_type": by_type,
            "by_status": by_status,
            "total_value": str(total_value)
        }
