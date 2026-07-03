"""
Gap 2 Fix — Trust Formula Runtime Engine
=========================================
Implements Tu(t) = α·Pu(t) + β·Cu(t) − γ·Du(t) − δ·Uu(t)
as a first-class runtime service, not just a data-generation
helper.

Design decisions
-----------------
1. The four components (P, C, D, U) are each estimated by dedicated
   sub-models or sub-formulas so the ML predictions feed INTO the
   formula rather than bypassing it.

2. Component estimators are either:
   - Direct ML sub-models (Ridge / GB trained on component-specific
     feature subsets), OR
   - Rule-based fallbacks when no trained model is available.

3. Weights α, β, γ, δ are loaded from config (see trust_weights.py)
   and can be overridden per-platform via environment variables.

4. The formula is applied during every FL aggregation round so that
   the final global trust score reflects the theoretical framework.

Runtime call path
-----------------
HTTP POST /api/trust-scores/formula-score
    │
    ▼
TrustFormulaEngine.compute(params) 
    │
    ├── _estimate_P()  → performance component [0,1]
    ├── _estimate_C()  → communication component [0,1]
    ├── _estimate_D()  → dispute impact component [0,1]
    └── _estimate_U()  → uncertainty component [0,1]
    │
    ▼
  Tu(t) = α·P + β·C − γ·D − δ·U   (clipped to [0,100])
    │
    ▼
  Return TrustFormulaResult (score, components, weights, confidence)
"""

from __future__ import annotations

import math
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Tuple
import numpy as np

from .trust_weights import TrustWeights, get_weights


# ---------------------------------------------------------------------------
# Data contracts
# ---------------------------------------------------------------------------

@dataclass
class PerformanceParams:
    """Pu(t) inputs — project delivery & quality."""
    on_time_delivery_rate: float       # [0, 1]
    project_completion_rate: float     # [0, 1]
    avg_quality_rating: float          # [1, 5]
    quality_consistency: float         # [0, 1]


@dataclass
class CommunicationParams:
    """Cu(t) inputs — responsiveness & reliability."""
    avg_communication_rating: float    # [1, 5]
    avg_response_time_hours: float     # ≥ 0  (lower = better)
    avg_messages_per_project: float    # ≥ 0
    response_consistency: float = 0.8  # [0, 1]  default if unknown


@dataclass
class DisputeParams:
    """Du(t) inputs — dispute frequency & severity."""
    dispute_rate: float                # [0, 1]  (higher = worse)
    payment_delay_rate: float          # [0, 1]  (higher = worse)
    revision_rate: float               # [0, 1]  (higher = worse)
    severity_weight: float = 1.0       # multiplier for dispute severity


@dataclass
class UncertaintyParams:
    """Uu(t) inputs — behavioural variance."""
    score_variance: float = 0.0        # variance of recent trust scores
    activity_gap_days: float = 0.0     # days since last activity
    total_projects: int = 0            # more projects → lower uncertainty
    is_new_user: bool = False


@dataclass
class TrustFormulaParams:
    """Full parameter bundle for one Tu(t) computation."""
    performance: PerformanceParams
    communication: CommunicationParams
    dispute: DisputeParams
    uncertainty: UncertaintyParams
    evaluation_time: Optional[str] = None   # ISO-8601; defaults to now


@dataclass
class TrustFormulaResult:
    """Full output of one Tu(t) computation."""
    trust_score: float          # final Tu(t) clipped to [0, 100]
    
    # Individual normalized components [0, 1]
    P_performance: float
    C_communication: float
    D_dispute: float
    U_uncertainty: float

    # Effective weights used
    alpha: float
    beta: float
    gamma: float
    delta: float

    # Confidence: how much data was available [0, 1]
    confidence: float

    # Decomposed contribution of each component to the final score
    contribution_P: float
    contribution_C: float
    contribution_D: float
    contribution_U: float

    def to_dict(self) -> Dict:
        return asdict(self)


# ---------------------------------------------------------------------------
# Formula Engine
# ---------------------------------------------------------------------------

class TrustFormulaEngine:
    """
    Runtime implementation of Tu(t) = α·Pu(t) + β·Cu(t) − γ·Du(t) − δ·Uu(t)

    Each of the four components is normalized to [0, 1] before the
    linear combination so that the weighted sum always stays within
    a predictable range before the final [0, 100] scaling.

    The engine can optionally accept ML-model-estimated component
    values (from the ensemble sub-models) to replace the rule-based
    estimators, giving the best of both worlds: formula transparency
    + ML accuracy.
    """

    def __init__(self, weights: Optional[TrustWeights] = None):
        self.weights = weights or get_weights()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def compute(
        self,
        params: TrustFormulaParams,
        ml_estimates: Optional[Dict[str, float]] = None,
    ) -> TrustFormulaResult:
        """
        Evaluate Tu(t) for a given parameter bundle.

        Parameters
        ----------
        params:       Full set of behavioral parameters.
        ml_estimates: Optional dict with keys "P", "C", "D", "U" each
                      in [0, 1], coming from trained ML sub-models.
                      When provided, these override the rule-based
                      estimators for the corresponding component.

        Returns
        -------
        TrustFormulaResult with score, components, weights, confidence.
        """
        ml = ml_estimates or {}

        # --- Estimate each component ---
        P = float(ml.get("P") if "P" in ml else self._estimate_P(params.performance))
        C = float(ml.get("C") if "C" in ml else self._estimate_C(params.communication))
        D = float(ml.get("D") if "D" in ml else self._estimate_D(params.dispute))
        U = float(ml.get("U") if "U" in ml else self._estimate_U(params.uncertainty))

        # Clamp all components to [0, 1]
        P = np.clip(P, 0.0, 1.0)
        C = np.clip(C, 0.0, 1.0)
        D = np.clip(D, 0.0, 1.0)
        U = np.clip(U, 0.0, 1.0)

        # --- Apply the formula  Tu(t) = α·P + β·C − γ·D − δ·U ---
        α = self.weights.alpha
        β = self.weights.beta
        γ = self.weights.gamma
        δ = self.weights.delta

        raw_score = α * P + β * C - γ * D - δ * U

        # Scale raw score to [0, 100].
        # The theoretical maximum is α + β = 0.55 (when D=0, U=0).
        # The theoretical minimum is −γ − δ = −0.45 (when P=0, C=0).
        # We map [min, max] → [0, 100] linearly.
        theoretical_min = -(γ + δ)
        theoretical_max = α + β
        score_0_100 = (
            (raw_score - theoretical_min)
            / (theoretical_max - theoretical_min)
            * 100.0
        )
        score_0_100 = float(np.clip(score_0_100, 0.0, 100.0))

        # --- Confidence: penalise new users and high uncertainty ---
        confidence = self._estimate_confidence(params.uncertainty)

        # --- Contribution breakdown ---
        total_magnitude = α * P + β * C + γ * D + δ * U + 1e-9
        contrib_P = (α * P / total_magnitude) * score_0_100
        contrib_C = (β * C / total_magnitude) * score_0_100
        contrib_D = -(γ * D / total_magnitude) * score_0_100
        contrib_U = -(δ * U / total_magnitude) * score_0_100

        return TrustFormulaResult(
            trust_score=score_0_100,
            P_performance=P,
            C_communication=C,
            D_dispute=D,
            U_uncertainty=U,
            alpha=α,
            beta=β,
            gamma=γ,
            delta=δ,
            confidence=confidence,
            contribution_P=contrib_P,
            contribution_C=contrib_C,
            contribution_D=contrib_D,
            contribution_U=contrib_U,
        )

    def compute_from_fl_round(
        self,
        client_results: List[Dict[str, float]],
        sample_counts: List[int],
    ) -> float:
        """
        Apply the formula during FL aggregation.

        Each client submits its local P, C, D, U estimates along with
        its sample count.  The coordinator computes a sample-weighted
        average of each component, then evaluates Tu(t) once globally.

        Parameters
        ----------
        client_results:  List of dicts, each with keys P, C, D, U.
        sample_counts:   Number of local samples per client.

        Returns
        -------
        Global trust score in [0, 100].
        """
        if not client_results:
            return 50.0  # default for empty rounds

        total = sum(sample_counts)
        weights = [n / total for n in sample_counts]

        def wavg(key: str) -> float:
            return sum(r[key] * w for r, w in zip(client_results, weights))

        P_global = wavg("P")
        C_global = wavg("C")
        D_global = wavg("D")
        U_global = wavg("U")

        # Re-use compute() with pre-estimated components
        dummy_params = TrustFormulaParams(
            performance=PerformanceParams(0, 0, 3, 0.5),
            communication=CommunicationParams(3, 12, 10),
            dispute=DisputeParams(0, 0, 0),
            uncertainty=UncertaintyParams(),
        )
        result = self.compute(
            dummy_params,
            ml_estimates={"P": P_global, "C": C_global, "D": D_global, "U": U_global},
        )
        return result.trust_score

    # ------------------------------------------------------------------
    # Component estimators (rule-based fallbacks)
    # ------------------------------------------------------------------

    def _estimate_P(self, p: PerformanceParams) -> float:
        """
        Performance component.
        P = w1·on_time + w2·completion + w3·(quality/5) + w4·consistency
        Normalized to [0, 1].
        """
        on_time    = np.clip(p.on_time_delivery_rate, 0, 1)
        completion = np.clip(p.project_completion_rate, 0, 1)
        quality    = np.clip((p.avg_quality_rating - 1) / 4, 0, 1)  # [1,5] → [0,1]
        consistency = np.clip(p.quality_consistency, 0, 1)

        # Internal sub-weights (sum to 1.0)
        P = 0.30 * on_time + 0.30 * completion + 0.25 * quality + 0.15 * consistency
        return float(P)

    def _estimate_C(self, c: CommunicationParams) -> float:
        """
        Communication reliability component.
        C = w1·(comm_rating/5) + w2·response_speed + w3·message_density
        Normalized to [0, 1].
        """
        comm_rating = np.clip((c.avg_communication_rating - 1) / 4, 0, 1)

        # Response speed: 0 h → 1.0, 24 h → 0.0, >24 h → 0.0
        response_speed = 1.0 - np.clip(c.avg_response_time_hours / 24.0, 0, 1)

        # Message density: treat 30 messages/project as saturation
        msg_density = np.clip(c.avg_messages_per_project / 30.0, 0, 1)

        consistency = np.clip(c.response_consistency, 0, 1)

        C = 0.35 * comm_rating + 0.35 * response_speed + 0.20 * msg_density + 0.10 * consistency
        return float(C)

    def _estimate_D(self, d: DisputeParams) -> float:
        """
        Dispute impact component — higher = worse.
        D = w1·dispute_rate + w2·payment_delay + w3·revision_rate
        Normalized to [0, 1].  The formula subtracts γ·D so high D
        lowers the final score.
        """
        dr = np.clip(d.dispute_rate, 0, 1)
        pd = np.clip(d.payment_delay_rate, 0, 1)
        rr = np.clip(d.revision_rate, 0, 1)
        severity = np.clip(d.severity_weight, 0, 2)

        D_raw = 0.50 * dr + 0.30 * pd + 0.20 * rr
        D = np.clip(D_raw * severity, 0, 1)
        return float(D)

    def _estimate_U(self, u: UncertaintyParams) -> float:
        """
        Uncertainty component — higher = worse.
        U combines score variance, inactivity, and experience thinness.
        Normalized to [0, 1].
        """
        # Variance contribution (cap at variance of 400 ≈ std 20 points)
        var_contrib = np.clip(u.score_variance / 400.0, 0, 1)

        # Inactivity penalty (cap at 180 days)
        inactivity = np.clip(u.activity_gap_days / 180.0, 0, 1)

        # Experience thinness: 0 projects → 1.0, 50+ projects → 0.0
        exp_thinness = 1.0 - np.clip(u.total_projects / 50.0, 0, 1)

        # New-user hard flag
        new_user_penalty = 0.5 if u.is_new_user else 0.0

        U = max(
            0.40 * var_contrib + 0.30 * inactivity + 0.30 * exp_thinness,
            new_user_penalty,
        )
        return float(np.clip(U, 0, 1))

    @staticmethod
    def _estimate_confidence(u: UncertaintyParams) -> float:
        """
        Confidence score [0, 1].
        High confidence when: many projects, recent activity, low variance.
        """
        exp_conf = min(u.total_projects / 50.0, 1.0)
        recency_conf = 1.0 - np.clip(u.activity_gap_days / 180.0, 0, 1)
        variance_conf = 1.0 - np.clip(u.score_variance / 400.0, 0, 1)

        if u.is_new_user:
            return 0.20  # very low confidence for brand-new users

        confidence = 0.50 * exp_conf + 0.30 * recency_conf + 0.20 * variance_conf
        return float(np.clip(confidence, 0.05, 0.99))
