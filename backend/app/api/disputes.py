"""
Disputes API Routes
Handles dispute raising and AI-powered resolution
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from ..database import get_db
from ..services.dispute_service import DisputeService
from ..services.project_service import ProjectService
from ..services.auth_service import AuthService
from .auth import oauth2_scheme

router = APIRouter()


# ── H-2 Fix: root GET endpoint so GET /api/disputes returns a list ──────────
@router.get("", summary="List disputes for the current user")
@router.get("/", include_in_schema=False)
async def list_disputes(
    user_id: Optional[int] = None,
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """
    Returns disputes filtered by user_id and/or status.
    Called by the frontend disputeService.getDisputes().
    """
    dispute_service = DisputeService(db)
    if user_id:
        disputes = dispute_service.get_user_disputes(
            user_id=user_id, status=status, skip=skip, limit=limit
        )
    else:
        # Return all disputes (service may scope to auth user; fallback to empty list)
        try:
            disputes = dispute_service.get_all_disputes(status=status, skip=skip, limit=limit)
        except AttributeError:
            disputes = []
    return {
        "disputes": disputes,
        "total": len(disputes),
    }


async def get_current_user_dependency(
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


@router.post("/raise/{project_id}")
async def raise_dispute(
    project_id: int,
    reason: str = Query(..., min_length=10, max_length=1000),
    evidence: Optional[str] = Query(None, max_length=2000),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """
    Raise a dispute for a project
    
    - **project_id**: Project to dispute
    - **reason**: Reason for dispute (10-1000 characters)
    - **evidence**: Optional supporting evidence
    """
    project_service = ProjectService(db)
    project = project_service.get_project(project_id)
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # Check if user is part of the project
    if project.freelancer_id != current_user.id and project.client_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only project participants can raise disputes"
        )
    
    # Check if dispute already exists
    if project.dispute_raised and not project.dispute_resolved:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Dispute already exists for this project"
        )
    
    dispute_service = DisputeService(db)
    dispute = dispute_service.raise_dispute(
        project_id=project_id,
        raised_by=current_user.id,
        reason=reason,
        evidence=evidence
    )
    
    return {
        "message": "Dispute raised successfully",
        "dispute_id": dispute["id"],
        "project_id": project_id,
        "status": "pending"
    }


@router.post("/resolve/{project_id}")
async def resolve_dispute_ai(
    project_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """
    AI-powered dispute resolution
    
    Analyzes project history, communications, and evidence to suggest resolution
    """
    project_service = ProjectService(db)
    project = project_service.get_project(project_id)
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    if not project.dispute_raised:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No dispute exists for this project"
        )
    
    if project.dispute_resolved:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Dispute already resolved"
        )
    
    dispute_service = DisputeService(db)
    
    try:
        resolution = dispute_service.ai_resolve_dispute(project_id)
        
        return {
            "message": "AI analysis completed",
            "project_id": project_id,
            "recommendation": resolution["recommendation"],
            "confidence": resolution["confidence"],
            "reasoning": resolution["reasoning"],
            "suggested_action": resolution["suggested_action"]
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"AI resolution failed: {str(e)}"
        )


@router.post("/accept-resolution/{project_id}")
async def accept_dispute_resolution(
    project_id: int,
    resolution_decision: str = Query(..., regex="^(accept_freelancer|accept_client|partial_both)$"),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """
    Accept and finalize dispute resolution
    
    - **resolution_decision**: Decision type
      - accept_freelancer: Favor freelancer
      - accept_client: Favor client
      - partial_both: Partial compensation both sides
    """
    project_service = ProjectService(db)
    project = project_service.get_project(project_id)
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    if not project.dispute_raised:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No dispute to resolve"
        )
    
    dispute_service = DisputeService(db)
    result = dispute_service.finalize_dispute_resolution(
        project_id=project_id,
        resolution_decision=resolution_decision,
        resolved_by=current_user.id
    )
    
    return {
        "message": "Dispute resolved successfully",
        "project_id": project_id,
        "resolution": resolution_decision,
        "final_status": result["status"]
    }


@router.get("/project/{project_id}")
async def get_project_disputes(
    project_id: int,
    db: Session = Depends(get_db)
):
    """
    Get all disputes for a specific project
    """
    dispute_service = DisputeService(db)
    disputes = dispute_service.get_project_disputes(project_id)
    
    if not disputes:
        return {"message": "No disputes found for this project", "disputes": []}
    
    return {"project_id": project_id, "disputes": disputes}


@router.get("/user/{user_id}")
async def get_user_disputes(
    user_id: int,
    status: Optional[str] = Query(None, regex="^(pending|resolved)$"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """
    Get all disputes involving a specific user
    
    - **user_id**: User ID
    - **status**: Filter by dispute status (optional)
    - **skip**: Pagination offset
    - **limit**: Maximum results
    """
    dispute_service = DisputeService(db)
    disputes = dispute_service.get_user_disputes(
        user_id=user_id,
        status=status,
        skip=skip,
        limit=limit
    )
    
    return {
        "user_id": user_id,
        "total_disputes": len(disputes),
        "disputes": disputes
    }


@router.get("/stats/{user_id}")
async def get_dispute_statistics(
    user_id: int,
    db: Session = Depends(get_db)
):
    """
    Get dispute statistics for a user
    
    Returns metrics like:
    - Total disputes raised
    - Disputes won/lost
    - Resolution success rate
    """
    dispute_service = DisputeService(db)
    stats = dispute_service.get_dispute_statistics(user_id)
    
    return stats
