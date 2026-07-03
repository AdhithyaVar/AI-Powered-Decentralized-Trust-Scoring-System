"""
Gap 2 Fix — Formula Score API Router
======================================
POST /api/trust-scores/formula-score
    Accepts explicit P, C, D, U parameters and returns a computed
    Tu(t) = α·P + β·C − γ·D − δ·U score in real-time.

POST /api/trust-scores/formula-score/{user_id}
    Computes the formula score from the user's database history.

GET  /api/trust-scores/formula-weights
    Returns the currently active weight coefficients and their rationale.
"""

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from typing import Optional, Dict

from ..database import get_db
from ..services.trust_service import TrustService
from ..ml.trust_formula_engine import (
    PerformanceParams,
    CommunicationParams,
    DisputeParams,
    UncertaintyParams,
)
from ..ml.trust_weights import get_weights, get_preset, PRESETS

router = APIRouter()


# ---------------------------------------------------------------------------
# Request / Response schemas
# ---------------------------------------------------------------------------

class PerformanceIn(BaseModel):
    on_time_delivery_rate: float = Field(0.8, ge=0, le=1)
    project_completion_rate: float = Field(0.85, ge=0, le=1)
    avg_quality_rating: float = Field(4.0, ge=1, le=5)
    quality_consistency: float = Field(0.8, ge=0, le=1)


class CommunicationIn(BaseModel):
    avg_communication_rating: float = Field(4.0, ge=1, le=5)
    avg_response_time_hours: float = Field(8.0, ge=0)
    avg_messages_per_project: float = Field(20.0, ge=0)
    response_consistency: float = Field(0.8, ge=0, le=1)


class DisputeIn(BaseModel):
    dispute_rate: float = Field(0.05, ge=0, le=1)
    payment_delay_rate: float = Field(0.02, ge=0, le=1)
    revision_rate: float = Field(0.10, ge=0, le=1)
    severity_weight: float = Field(1.0, ge=0, le=2)


class UncertaintyIn(BaseModel):
    score_variance: float = Field(0.0, ge=0)
    activity_gap_days: float = Field(0.0, ge=0)
    total_projects: int = Field(10, ge=0)
    is_new_user: bool = Field(False)


class MLEstimatesIn(BaseModel):
    """Optional ML-estimated component values in [0, 1]."""
    P: Optional[float] = Field(None, ge=0, le=1)
    C: Optional[float] = Field(None, ge=0, le=1)
    D: Optional[float] = Field(None, ge=0, le=1)
    U: Optional[float] = Field(None, ge=0, le=1)


class FormulaScoreRequest(BaseModel):
    """Full request body for POST /formula-score."""
    performance: PerformanceIn = Field(default_factory=PerformanceIn)
    communication: CommunicationIn = Field(default_factory=CommunicationIn)
    dispute: DisputeIn = Field(default_factory=DisputeIn)
    uncertainty: UncertaintyIn = Field(default_factory=UncertaintyIn)
    ml_estimates: Optional[MLEstimatesIn] = None


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post(
    "/formula-score",
    summary="Compute runtime Tu(t) formula score",
    tags=["Trust Scores"],
)
def compute_formula_score(
    body: FormulaScoreRequest,
    db: Session = Depends(get_db),
):
    """
    **Gap 2 Fix** — Compute Tu(t) = α·P + β·C − γ·D − δ·U in real time.

    Accepts explicit behavioral parameters for each of the four
    components.  Optionally accepts ML-estimated component values
    (P, C, D, U each in [0,1]) which override the rule-based
    estimators for higher accuracy.

    Returns the final trust score, per-component values, weight
    coefficients, confidence estimate, and a decomposition showing
    each component's contribution to the final score.
    """
    service = TrustService(db)

    try:
        perf = PerformanceParams(**body.performance.model_dump())
        comm = CommunicationParams(**body.communication.model_dump())
        disp = DisputeParams(**body.dispute.model_dump())
        unc  = UncertaintyParams(**body.uncertainty.model_dump())

        ml_est = None
        if body.ml_estimates:
            ml_est = {
                k: v for k, v in body.ml_estimates.model_dump().items()
                if v is not None
            }

        result = service.calculate_formula_score(perf, comm, disp, unc, ml_est)

        w = get_weights()
        return {
            "status": "ok",
            "formula": "Tu(t) = α·P(t) + β·C(t) − γ·D(t) − δ·U(t)",
            "result": result.to_dict(),
            "weights_used": w.summary(),
        }

    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post(
    "/formula-score/{user_id}",
    summary="Compute formula score from user's database history",
    tags=["Trust Scores"],
)
def compute_formula_score_for_user(
    user_id: int = Path(..., gt=0),
    include_explanation: bool = Query(True),
    db: Session = Depends(get_db),
):
    """
    **Gap 2 Fix** — Compute Tu(t) for an existing user from their
    stored project history.

    Extracts P, C, D, U parameter values from the database and
    applies the formula at runtime, ensuring the theoretical
    trust formula governs all production trust scores.
    """
    service = TrustService(db)
    try:
        result = service.calculate_formula_score_from_db(user_id, include_explanation)
        return {"status": "ok", "user_id": user_id, "result": result}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get(
    "/formula-weights",
    summary="Get current trust formula weight coefficients",
    tags=["Trust Scores"],
)
def get_formula_weights(preset: Optional[str] = Query(None)):
    """
    **Gap 5 Fix** — Return the active weight coefficients α, β, γ, δ
    with rationale.

    Pass ?preset=quality_first (or dispute_sensitive, new_platform,
    balanced) to preview an alternative weight configuration.
    """
    if preset:
        try:
            weights = get_preset(preset)
        except KeyError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
    else:
        weights = get_weights()

    return {
        "formula": "Tu(t) = α·P(t) + β·C(t) − γ·D(t) − δ·U(t)",
        "weights": weights.summary(),
        "available_presets": list(PRESETS.keys()),
        "override_via_env": {
            "TRUST_WEIGHT_ALPHA": "Performance weight",
            "TRUST_WEIGHT_BETA":  "Communication weight",
            "TRUST_WEIGHT_GAMMA": "Dispute impact weight",
            "TRUST_WEIGHT_DELTA": "Uncertainty weight",
        },
    }
