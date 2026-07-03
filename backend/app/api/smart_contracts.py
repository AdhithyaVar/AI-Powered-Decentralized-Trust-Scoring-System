"""
Smart Contracts API
Endpoints for contract management, escrow, and milestones
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from ..database import get_db
from ..services.auth_service import AuthService
from .auth import oauth2_scheme
from ..smart_contracts.contract_manager import ContractManager
from ..blockchain.blockchain_service import BlockchainService
from ..models.user import User
from pydantic import BaseModel

router = APIRouter()


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    """Dependency to get current authenticated user"""
    auth_service = AuthService(db)
    user = auth_service.get_current_user(token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials"
        )
    return user


# Pydantic schemas
class MilestoneCreate(BaseModel):
    title: str
    description: str
    amount: float
    due_date: str
    deliverables: List[str]
    acceptance_criteria: List[str]


class ContractCreate(BaseModel):
    freelancer_id: int
    project_id: int
    contract_type: str  # fixed_price, hourly, milestone_based, retainer
    total_amount: float
    terms: dict
    duration_days: int = 30
    milestones: Optional[List[MilestoneCreate]] = None


class ContractSign(BaseModel):
    signature: str


class EscrowDeposit(BaseModel):
    amount: float


class MilestoneSubmit(BaseModel):
    submission_data: dict
    attachments: Optional[List[dict]] = None


class MilestoneApprove(BaseModel):
    feedback: Optional[str] = None
    quality_rating: Optional[int] = None


class MilestoneReject(BaseModel):
    reason: str
    required_changes: List[str]


class DisputeRaise(BaseModel):
    reason: str
    details: dict


class DisputeResolve(BaseModel):
    resolution: str
    outcome: dict


class ContractCancel(BaseModel):
    reason: str


# Global contract manager instance
_contract_manager = None


def get_contract_manager(db: Session = Depends(get_db)) -> ContractManager:
    """Get or create contract manager instance"""
    global _contract_manager
    if _contract_manager is None:
        blockchain_service = BlockchainService(db)
        _contract_manager = ContractManager(db, blockchain_service)
    return _contract_manager


@router.post("/contracts", status_code=status.HTTP_201_CREATED)
async def create_contract(
    contract_data: ContractCreate,
    current_user: User = Depends(get_current_user),
    contract_manager: ContractManager = Depends(get_contract_manager)
):
    """
    Create a new smart contract
    
    - Client creates contract with freelancer
    - Optionally include milestones
    - Contract starts in DRAFT status
    """
    try:
        # Convert milestones to dict format if provided
        milestones = None
        if contract_data.milestones:
            milestones = [ms.dict() for ms in contract_data.milestones]
        
        contract = contract_manager.create_contract(
            client_id=current_user.id,
            freelancer_id=contract_data.freelancer_id,
            project_id=contract_data.project_id,
            contract_type=contract_data.contract_type,
            total_amount=contract_data.total_amount,
            terms=contract_data.terms,
            duration_days=contract_data.duration_days,
            milestones=milestones
        )
        
        return {
            "message": "Contract created successfully",
            "contract": contract.get_contract_summary()
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/contracts/{contract_id}/sign")
async def sign_contract(
    contract_id: str,
    sign_data: ContractSign,
    current_user: User = Depends(get_current_user),
    contract_manager: ContractManager = Depends(get_contract_manager)
):
    """
    Sign a contract
    
    - Both parties must sign to activate
    - Contract becomes ACTIVE when both signed
    """
    try:
        contract = contract_manager.sign_contract(
            contract_id=contract_id,
            user_id=current_user.id,
            signature=sign_data.signature
        )
        
        return {
            "message": "Contract signed successfully",
            "contract": contract.get_contract_summary()
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/contracts/{contract_id}/fund")
async def fund_contract(
    contract_id: str,
    deposit_data: EscrowDeposit,
    current_user: User = Depends(get_current_user),
    contract_manager: ContractManager = Depends(get_contract_manager)
):
    """
    Deposit funds to contract escrow
    
    - Only client can fund
    - Funds held in escrow until milestone completion
    """
    try:
        transaction = contract_manager.fund_contract(
            contract_id=contract_id,
            client_id=current_user.id,
            amount=deposit_data.amount
        )
        
        return {
            "message": "Funds deposited to escrow successfully",
            "transaction": transaction
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/contracts/{contract_id}/milestones/{milestone_id}/submit")
async def submit_milestone(
    contract_id: str,
    milestone_id: str,
    submission: MilestoneSubmit,
    current_user: User = Depends(get_current_user),
    contract_manager: ContractManager = Depends(get_contract_manager)
):
    """
    Submit milestone for review
    
    - Freelancer submits completed work
    - Includes deliverables and evidence
    """
    try:
        milestone = contract_manager.submit_milestone(
            contract_id=contract_id,
            milestone_id=milestone_id,
            freelancer_id=current_user.id,
            submission_data=submission.submission_data,
            attachments=submission.attachments
        )
        
        return {
            "message": "Milestone submitted successfully",
            "milestone": milestone
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/contracts/{contract_id}/milestones/{milestone_id}/approve")
async def approve_milestone(
    contract_id: str,
    milestone_id: str,
    approval: MilestoneApprove,
    current_user: User = Depends(get_current_user),
    contract_manager: ContractManager = Depends(get_contract_manager)
):
    """
    Approve milestone and release payment
    
    - Client approves completed work
    - Automatic payment release from escrow
    - Updates trust scores
    """
    try:
        result = contract_manager.approve_milestone(
            contract_id=contract_id,
            milestone_id=milestone_id,
            client_id=current_user.id,
            feedback=approval.feedback,
            quality_rating=approval.quality_rating
        )
        
        return {
            "message": "Milestone approved and payment released",
            "result": result
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/contracts/{contract_id}/milestones/{milestone_id}/reject")
async def reject_milestone(
    contract_id: str,
    milestone_id: str,
    rejection: MilestoneReject,
    current_user: User = Depends(get_current_user),
    contract_manager: ContractManager = Depends(get_contract_manager)
):
    """
    Reject milestone submission
    
    - Client rejects work requiring changes
    - Provides feedback and required changes
    """
    try:
        milestone = contract_manager.reject_milestone(
            contract_id=contract_id,
            milestone_id=milestone_id,
            client_id=current_user.id,
            reason=rejection.reason,
            required_changes=rejection.required_changes
        )
        
        return {
            "message": "Milestone rejected",
            "milestone": milestone
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/contracts/{contract_id}/dispute")
async def raise_dispute(
    contract_id: str,
    dispute_data: DisputeRaise,
    current_user: User = Depends(get_current_user),
    contract_manager: ContractManager = Depends(get_contract_manager)
):
    """
    Raise dispute on contract
    
    - Either party can raise dispute
    - Contract enters DISPUTED status
    - Triggers DAO review process
    """
    try:
        dispute = contract_manager.raise_dispute(
            contract_id=contract_id,
            raised_by=current_user.id,
            reason=dispute_data.reason,
            details=dispute_data.details
        )
        
        return {
            "message": "Dispute raised successfully",
            "dispute": dispute
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/contracts/{contract_id}/dispute/resolve")
async def resolve_dispute(
    contract_id: str,
    resolution_data: DisputeResolve,
    current_user: User = Depends(get_current_user),
    contract_manager: ContractManager = Depends(get_contract_manager)
):
    """
    Resolve contract dispute
    
    - System or DAO resolves dispute
    - Applies outcome (refunds, payments)
    """
    try:
        # In production, verify resolver authority (DAO, admin, etc.)
        resolution = contract_manager.resolve_dispute(
            contract_id=contract_id,
            resolution=resolution_data.resolution,
            outcome=resolution_data.outcome,
            resolved_by=f"user_{current_user.id}"
        )
        
        return {
            "message": "Dispute resolved successfully",
            "resolution": resolution
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/contracts/{contract_id}/cancel")
async def cancel_contract(
    contract_id: str,
    cancel_data: ContractCancel,
    current_user: User = Depends(get_current_user),
    contract_manager: ContractManager = Depends(get_contract_manager)
):
    """
    Cancel contract
    
    - Either party can initiate cancellation
    - Refunds escrow balance to client
    """
    try:
        cancellation = contract_manager.cancel_contract(
            contract_id=contract_id,
            cancelled_by=current_user.id,
            reason=cancel_data.reason
        )
        
        return {
            "message": "Contract cancelled successfully",
            "cancellation": cancellation
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/contracts/{contract_id}")
async def get_contract(
    contract_id: str,
    current_user: User = Depends(get_current_user),
    contract_manager: ContractManager = Depends(get_contract_manager)
):
    """Get contract details with milestones and escrow info"""
    try:
        contract_details = contract_manager.get_contract_with_details(contract_id)
        
        # Verify user has access to this contract
        contract = contract_details['contract']
        if current_user.id not in [contract['client_id'], contract['freelancer_id']]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this contract"
            )
        
        return contract_details
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/contracts")
async def get_user_contracts(
    status: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    contract_manager: ContractManager = Depends(get_contract_manager)
):
    """Get all contracts for current user"""
    try:
        contracts = contract_manager.get_user_contracts(
            user_id=current_user.id,
            status=status
        )
        
        return {
            "contracts": contracts,
            "total": len(contracts)
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/escrow/summary")
async def get_escrow_summary(
    current_user: User = Depends(get_current_user),
    contract_manager: ContractManager = Depends(get_contract_manager)
):
    """Get escrow summary for current user"""
    try:
        summary = contract_manager.escrow_service.get_escrow_summary()
        
        # Get user's pending escrows
        user_escrows = contract_manager.escrow_service.get_user_pending_escrows(
            user_id=current_user.id
        )
        
        return {
            "platform_summary": summary,
            "user_pending_escrows": user_escrows
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/admin/run-automated-tasks")
async def run_automated_tasks(
    current_user: User = Depends(get_current_user),
    contract_manager: ContractManager = Depends(get_contract_manager)
):
    """
    Run automated contract tasks (admin/cron endpoint)
    
    - Checks overdue milestones
    - Processes auto-approvals
    - Checks expired contracts
    """
    # In production, verify admin role
    try:
        result = contract_manager.run_automated_tasks()
        
        return {
            "message": "Automated tasks completed",
            "result": result
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
