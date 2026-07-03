"""
Smart Contracts API
REST endpoints for contract management
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from decimal import Decimal

from ..database import get_db
from ..smart_contracts.contract_manager import ContractManager
from ..smart_contracts.base_contract import ContractStatus
from ..blockchain.blockchain_service import BlockchainService
from pydantic import BaseModel, Field


router = APIRouter()


# Dependency to get contract manager — defined FIRST so all routes can use it
def get_contract_manager(db: Session = Depends(get_db)) -> ContractManager:
    """Get contract manager instance"""
    blockchain_service = BlockchainService(db)
    return ContractManager(db, blockchain_service)


# ── H-2 Fix: root GET endpoint so GET /api/contracts returns a list ──────────
@router.get("", summary="List all contracts for the current user")
@router.get("/", include_in_schema=False)
async def list_contracts(
    user_id: Optional[str] = None,
    status_filter: Optional[str] = None,
    manager: ContractManager = Depends(get_contract_manager)
):
    """
    Returns all contracts.  Pass ?user_id=<id> to scope to a specific user.
    Called by the frontend contractService.getContracts().
    """
    status_enum = None
    if status_filter:
        try:
            status_enum = ContractStatus(status_filter)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status filter '{status_filter}'"
            )

    if user_id:
        contracts = manager.get_user_contracts(user_id, status_enum)
    else:
        # Return all contracts (paginated if needed)
        contracts = manager.get_all_contracts(status_enum)

    return {
        "success": True,
        "count": len(contracts),
        "contracts": [c.to_dict() for c in contracts],
    }


# Pydantic schemas
class MilestoneCreate(BaseModel):
    """Milestone creation schema"""
    title: str
    description: str
    amount: float
    deadline: Optional[datetime] = None
    deliverables: List[str] = []


class EscrowContractCreate(BaseModel):
    """Escrow contract creation schema"""
    project_id: str
    client_id: str
    freelancer_id: str
    amount: float = Field(gt=0)
    description: str
    terms: dict
    deadline: Optional[datetime] = None
    auto_release_days: int = Field(default=7, ge=1, le=30)


class MilestoneContractCreate(BaseModel):
    """Milestone contract creation schema"""
    project_id: str
    client_id: str
    freelancer_id: str
    description: str
    terms: dict
    milestones: List[MilestoneCreate]
    deadline: Optional[datetime] = None


class DisputeCreate(BaseModel):
    """Dispute creation schema"""
    contract_id: str
    reason: str
    raised_by: str


class EvidenceSubmit(BaseModel):
    """Evidence submission schema"""
    evidence_type: str
    content: str
    attachments: List[str] = []


class DisputeResolve(BaseModel):
    """Dispute resolution schema"""
    resolution: str
    notes: Optional[str] = None
    split_percentage: Optional[float] = Field(default=None, ge=0, le=1)


class WorkSubmission(BaseModel):
    """Work submission schema"""
    submission_details: dict
    notes: str


class MilestoneSubmission(BaseModel):
    """Milestone submission schema"""
    notes: str


# Escrow Contract Endpoints
@router.post("/escrow", status_code=status.HTTP_201_CREATED)
async def create_escrow_contract(
    contract_data: EscrowContractCreate,
    manager: ContractManager = Depends(get_contract_manager)
):
    """Create a new escrow contract"""
    try:
        contract = manager.create_escrow_contract(
            project_id=contract_data.project_id,
            client_id=contract_data.client_id,
            freelancer_id=contract_data.freelancer_id,
            amount=Decimal(str(contract_data.amount)),
            description=contract_data.description,
            terms=contract_data.terms,
            deadline=contract_data.deadline,
            auto_release_days=contract_data.auto_release_days
        )
        
        return {
            "success": True,
            "contract": contract.to_dict(),
            "message": "Escrow contract created successfully"
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/escrow/{contract_id}/deposit")
async def deposit_to_escrow(
    contract_id: str,
    amount: float,
    depositor_id: str,
    manager: ContractManager = Depends(get_contract_manager)
):
    """Deposit funds into escrow contract"""
    contract = manager.get_contract(contract_id)
    
    if not contract:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contract not found"
        )
    
    success = contract.deposit_funds(Decimal(str(amount)), depositor_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to deposit funds"
        )
    
    return {
        "success": True,
        "contract": contract.to_dict(),
        "message": "Funds deposited successfully"
    }


@router.post("/escrow/{contract_id}/submit-work")
async def submit_work(
    contract_id: str,
    freelancer_id: str,
    submission: WorkSubmission,
    manager: ContractManager = Depends(get_contract_manager)
):
    """Submit completed work for escrow contract"""
    contract = manager.get_contract(contract_id)
    
    if not contract:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contract not found"
        )
    
    success = contract.submit_work(freelancer_id, submission.submission_details)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to submit work"
        )
    
    return {
        "success": True,
        "contract": contract.to_dict(),
        "message": "Work submitted successfully"
    }


@router.post("/escrow/{contract_id}/approve-release")
async def approve_and_release(
    contract_id: str,
    approver_id: str,
    amount: Optional[float] = None,
    manager: ContractManager = Depends(get_contract_manager)
):
    """Approve work and release payment"""
    contract = manager.get_contract(contract_id)
    
    if not contract:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contract not found"
        )
    
    release_amount = Decimal(str(amount)) if amount else None
    success = contract.approve_and_release(approver_id, release_amount)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to approve and release payment"
        )
    
    return {
        "success": True,
        "contract": contract.to_dict(),
        "message": "Payment released successfully"
    }


# Milestone Contract Endpoints
@router.post("/milestone", status_code=status.HTTP_201_CREATED)
async def create_milestone_contract(
    contract_data: MilestoneContractCreate,
    manager: ContractManager = Depends(get_contract_manager)
):
    """Create a new milestone-based contract"""
    try:
        # Convert milestones to dict format
        milestones = [m.dict() for m in contract_data.milestones]
        
        contract = manager.create_milestone_contract(
            project_id=contract_data.project_id,
            client_id=contract_data.client_id,
            freelancer_id=contract_data.freelancer_id,
            description=contract_data.description,
            terms=contract_data.terms,
            milestones=milestones,
            deadline=contract_data.deadline
        )
        
        return {
            "success": True,
            "contract": contract.to_dict(),
            "message": "Milestone contract created successfully"
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/milestone/{contract_id}/deposit")
async def deposit_to_milestone(
    contract_id: str,
    amount: float,
    depositor_id: str,
    manager: ContractManager = Depends(get_contract_manager)
):
    """Deposit funds into milestone contract"""
    contract = manager.get_contract(contract_id)
    
    if not contract:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contract not found"
        )
    
    success = contract.deposit_funds(Decimal(str(amount)), depositor_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to deposit funds"
        )
    
    return {
        "success": True,
        "contract": contract.to_dict(),
        "message": "Funds deposited successfully"
    }


@router.post("/milestone/{contract_id}/milestones/{milestone_id}/start")
async def start_milestone(
    contract_id: str,
    milestone_id: str,
    user_id: str,
    manager: ContractManager = Depends(get_contract_manager)
):
    """Start working on a milestone"""
    contract = manager.get_contract(contract_id)
    
    if not contract:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contract not found"
        )
    
    success = contract.start_milestone(milestone_id, user_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to start milestone"
        )
    
    return {
        "success": True,
        "contract": contract.to_dict(),
        "message": "Milestone started successfully"
    }


@router.post("/milestone/{contract_id}/milestones/{milestone_id}/submit")
async def submit_milestone(
    contract_id: str,
    milestone_id: str,
    user_id: str,
    submission: MilestoneSubmission,
    manager: ContractManager = Depends(get_contract_manager)
):
    """Submit milestone for approval"""
    contract = manager.get_contract(contract_id)
    
    if not contract:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contract not found"
        )
    
    success = contract.submit_milestone(milestone_id, user_id, submission.notes)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to submit milestone"
        )
    
    return {
        "success": True,
        "contract": contract.to_dict(),
        "message": "Milestone submitted successfully"
    }


@router.post("/milestone/{contract_id}/milestones/{milestone_id}/approve")
async def approve_milestone(
    contract_id: str,
    milestone_id: str,
    user_id: str,
    notes: Optional[str] = None,
    manager: ContractManager = Depends(get_contract_manager)
):
    """Approve milestone and release payment"""
    contract = manager.get_contract(contract_id)
    
    if not contract:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contract not found"
        )
    
    success = contract.approve_milestone(milestone_id, user_id, notes)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to approve milestone"
        )
    
    return {
        "success": True,
        "contract": contract.to_dict(),
        "message": "Milestone approved and payment released"
    }


@router.post("/milestone/{contract_id}/milestones/{milestone_id}/reject")
async def reject_milestone(
    contract_id: str,
    milestone_id: str,
    user_id: str,
    reason: str,
    manager: ContractManager = Depends(get_contract_manager)
):
    """Reject milestone with reason"""
    contract = manager.get_contract(contract_id)
    
    if not contract:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contract not found"
        )
    
    success = contract.reject_milestone(milestone_id, user_id, reason)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to reject milestone"
        )
    
    return {
        "success": True,
        "contract": contract.to_dict(),
        "message": "Milestone rejected"
    }


# Dispute Contract Endpoints
@router.post("/disputes", status_code=status.HTTP_201_CREATED)
async def create_dispute(
    dispute_data: DisputeCreate,
    manager: ContractManager = Depends(get_contract_manager)
):
    """Create a new dispute"""
    try:
        dispute = manager.create_dispute_contract(
            original_contract_id=dispute_data.contract_id,
            dispute_reason=dispute_data.reason,
            raised_by=dispute_data.raised_by
        )
        
        if not dispute:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Original contract not found"
            )
        
        return {
            "success": True,
            "dispute": dispute.to_dict(),
            "message": "Dispute created successfully"
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/disputes/{dispute_id}/evidence")
async def submit_evidence(
    dispute_id: str,
    submitter_id: str,
    evidence: EvidenceSubmit,
    manager: ContractManager = Depends(get_contract_manager)
):
    """Submit evidence for dispute"""
    dispute = manager.get_contract(dispute_id)
    
    if not dispute:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dispute not found"
        )
    
    success = dispute.submit_evidence(
        submitter_id=submitter_id,
        evidence_type=evidence.evidence_type,
        content=evidence.content,
        attachments=evidence.attachments
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to submit evidence"
        )
    
    return {
        "success": True,
        "dispute": dispute.to_dict(),
        "message": "Evidence submitted successfully"
    }


@router.post("/disputes/{dispute_id}/analyze")
async def analyze_dispute(
    dispute_id: str,
    manager: ContractManager = Depends(get_contract_manager),
    db: Session = Depends(get_db)
):
    """Analyze dispute with AI"""
    dispute = manager.get_contract(dispute_id)
    
    if not dispute:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dispute not found"
        )
    
    # Get trust scores (mock data for now - integrate with trust service)
    trust_scores = {
        "client": 75.0,
        "freelancer": 80.0
    }
    
    # Get project history (mock data)
    project_history = {
        "client_disputes": 1,
        "freelancer_disputes": 0
    }
    
    analysis = manager.analyze_dispute_with_ai(
        dispute_id=dispute_id,
        trust_scores=trust_scores,
        project_history=project_history
    )
    
    return {
        "success": True,
        "analysis": analysis,
        "dispute": dispute.to_dict(),
        "message": "Dispute analyzed successfully"
    }


@router.post("/disputes/{dispute_id}/resolve")
async def resolve_dispute(
    dispute_id: str,
    resolver_id: str,
    resolution_data: DisputeResolve,
    manager: ContractManager = Depends(get_contract_manager)
):
    """Resolve a dispute"""
    from ..smart_contracts.dispute_contract import DisputeResolution
    
    dispute = manager.get_contract(dispute_id)
    
    if not dispute:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dispute not found"
        )
    
    # Convert string to enum
    resolution_map = {
        "favor_client": DisputeResolution.FAVOR_CLIENT,
        "favor_freelancer": DisputeResolution.FAVOR_FREELANCER,
        "partial_refund": DisputeResolution.PARTIAL_REFUND,
        "split_amount": DisputeResolution.SPLIT_AMOUNT,
        "no_fault": DisputeResolution.NO_FAULT
    }
    
    resolution = resolution_map.get(resolution_data.resolution)
    if not resolution:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid resolution type"
        )
    
    success = dispute.resolve(
        resolution=resolution,
        resolver_id=resolver_id,
        notes=resolution_data.notes,
        split_percentage=resolution_data.split_percentage
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to resolve dispute"
        )
    
    return {
        "success": True,
        "dispute": dispute.to_dict(),
        "message": "Dispute resolved successfully"
    }


# General Contract Endpoints
@router.get("/contracts/{contract_id}")
async def get_contract(
    contract_id: str,
    manager: ContractManager = Depends(get_contract_manager)
):
    """Get contract details"""
    contract = manager.get_contract(contract_id)
    
    if not contract:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contract not found"
        )
    
    return {
        "success": True,
        "contract": contract.to_dict()
    }


@router.get("/contracts/user/{user_id}")
async def get_user_contracts(
    user_id: str,
    status_filter: Optional[str] = None,
    manager: ContractManager = Depends(get_contract_manager)
):
    """Get all contracts for a user"""
    # Convert status string to enum if provided
    status_enum = None
    if status_filter:
        try:
            status_enum = ContractStatus(status_filter)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid status filter"
            )
    
    contracts = manager.get_user_contracts(user_id, status_enum)
    
    return {
        "success": True,
        "count": len(contracts),
        "contracts": [c.to_dict() for c in contracts]
    }


@router.get("/contracts/stats")
async def get_contract_stats(
    manager: ContractManager = Depends(get_contract_manager)
):
    """Get contract statistics"""
    stats = manager.get_contract_stats()
    
    return {
        "success": True,
        "stats": stats
    }


@router.post("/contracts/auto-release")
async def process_auto_releases(
    manager: ContractManager = Depends(get_contract_manager)
):
    """Process all eligible auto-releases"""
    processed = manager.process_auto_releases()
    
    return {
        "success": True,
        "count": len(processed),
        "processed": processed,
        "message": f"Processed {len(processed)} auto-releases"
    }
