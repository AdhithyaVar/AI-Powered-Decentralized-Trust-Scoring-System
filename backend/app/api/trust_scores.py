"""
Trust Scores API Routes
Handles trust score calculation and retrieval
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List

from ..database import get_db
from ..schemas.trust_score import TrustScoreResponse, TrustScoreCalculateRequest
from ..services.trust_service import TrustService
from ..services.auth_service import AuthService
from .auth import oauth2_scheme

router = APIRouter()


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


@router.get("/{user_id}/latest", response_model=TrustScoreResponse)
async def get_latest_trust_score(
    user_id: int,
    db: Session = Depends(get_db)
):
    """
    Get the latest trust score for a user
    
    - **user_id**: User ID to get trust score for
    """
    trust_service = TrustService(db)
    score = trust_service.get_latest_trust_score(user_id)
    
    if not score:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No trust score found for this user. Calculate one first."
        )
    
    return score


@router.post("/calculate/{user_id}", response_model=TrustScoreResponse, status_code=status.HTTP_201_CREATED)
async def calculate_trust_score(
    user_id: int,
    background_tasks: BackgroundTasks,
    include_explanation: bool = Query(True),
    store_on_blockchain: bool = Query(True),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """
    Calculate and store a new trust score for a user
    
    Uses trained ML models to evaluate:
    - Communication quality
    - Project completion history
    - Timeliness
    - Fraud risk
    
    - **user_id**: User to calculate score for
    - **include_explanation**: Include XAI explanation (default: true)
    - **store_on_blockchain**: Store hash on blockchain (default: true)
    """
    trust_service = TrustService(db)
    
    # Calculate trust score
    try:
        trust_score = trust_service.calculate_and_store_trust_score(
            user_id=user_id,
            include_explanation=include_explanation
        )
        
        # Store on blockchain in background if requested
        if store_on_blockchain:
            background_tasks.add_task(
                trust_service.store_on_blockchain,
                trust_score.id
            )
        
        return trust_score
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to calculate trust score: {str(e)}"
        )


@router.get("/{user_id}/history", response_model=List[TrustScoreResponse])
async def get_trust_score_history(
    user_id: int,
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db)
):
    """
    Get trust score history for a user
    
    - **user_id**: User ID
    - **limit**: Maximum number of historical scores to return (default: 10, max: 50)
    """
    trust_service = TrustService(db)
    history = trust_service.get_trust_score_history(user_id, limit=limit)
    
    if not history:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No trust score history found"
        )
    
    return history


@router.get("/{user_id}/trend")
async def get_trust_score_trend(
    user_id: int,
    db: Session = Depends(get_db)
):
    """
    Get trust score trend analysis
    
    Returns trend direction (improving/declining/stable) and statistics
    """
    trust_service = TrustService(db)
    trend = trust_service.analyze_trust_trend(user_id)
    
    if not trend:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Insufficient data for trend analysis"
        )
    
    return trend


@router.get("/compare/{user1_id}/{user2_id}")
async def compare_trust_scores(
    user1_id: int,
    user2_id: int,
    db: Session = Depends(get_db)
):
    """
    Compare trust scores between two users
    
    Useful for clients choosing between freelancers
    """
    trust_service = TrustService(db)
    comparison = trust_service.compare_trust_scores(user1_id, user2_id)
    
    if not comparison:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trust scores not found for one or both users"
        )
    
    return comparison


@router.get("/leaderboard")
async def get_trust_leaderboard(
    user_type: str = Query(..., regex="^(freelancer|client)$"),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """
    Get top users by trust score (leaderboard)
    
    - **user_type**: 'freelancer' or 'client'
    - **limit**: Number of top users to return
    """
    trust_service = TrustService(db)
    leaderboard = trust_service.get_trust_leaderboard(user_type, limit=limit)
    
    return leaderboard


@router.post("/{score_id}/verify-blockchain")
async def verify_blockchain_hash(
    score_id: int,
    db: Session = Depends(get_db)
):
    """
    Verify that a trust score's blockchain hash is valid
    
    - **score_id**: Trust score ID to verify
    """
    trust_service = TrustService(db)
    
    try:
        verified = trust_service.verify_blockchain_hash(score_id)
        
        return {
            "score_id": score_id,
            "verified": verified,
            "message": "Blockchain hash verified" if verified else "Verification failed"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Verification failed: {str(e)}"
        )


@router.get("/{user_id}/explanation")
async def get_trust_score_explanation(
    user_id: int,
    db: Session = Depends(get_db)
):
    """
    Get detailed explanation of trust score (Explainable AI)
    
    Returns feature importance and reasoning behind the score
    """
    trust_service = TrustService(db)
    explanation = trust_service.get_trust_explanation(user_id)
    
    if not explanation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No explanation available. Calculate trust score with include_explanation=true"
        )
    
    return explanation


@router.delete("/{score_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_trust_score(
    score_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """
    Delete a trust score (admin only - not implemented yet)
    
    For now, users cannot delete their trust scores
    """
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Trust scores cannot be deleted (immutability by design)"
    )
