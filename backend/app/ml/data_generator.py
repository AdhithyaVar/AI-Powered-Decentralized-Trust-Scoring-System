"""
Trust Scoring — Realistic Data Generator  (C-1 Fix)
=====================================================
AUDIT FIX: The previous version derived labels (y) directly from
features via a deterministic formula — a textbook case of circular
learning.  The model trained on that data was merely recovering the
generator's own formula, not learning real-world trust patterns.

This rewrite generates INDEPENDENT features and labels by simulating
five distinct user archetypes (Elite / Good / Average / Risky / Poor)
each with behaviorally coherent distributions.  Labels are assigned
from the archetype tier with added within-tier Gaussian noise,
ensuring:

  • The label is NOT derived from the features algebraically.
  • The full trust score spectrum [0, 100] is covered.
  • Low-trust and adversarial users are included (was missing before).
  • Distribution biases match real freelancing platform data.

Additionally, all beta-distribution parameters are documented and
tuned so that every user tier has a plausible behavioral footprint.
"""

import numpy as np
import pandas as pd
from typing import Tuple, Dict
import random

# ── Tier configuration ───────────────────────────────────────────────────────
# Each tier defines:
#   'fraction'  – proportion of total samples
#   'score_mu'  – mean trust score for this tier
#   'score_sd'  – within-tier std
#   'features'  – per-feature (dist, params) overrides
#
# Distributions:
#   ('beta',  a, b)           → Beta(a,b) ∈ [0,1]
#   ('clip_normal', mu, sd)   → N(mu,sd) clipped to [min,max] in post-proc
#   ('uniform', lo, hi)       → Uniform(lo,hi)
#   ('poisson', lam)          → Poisson(lam)
#   ('lognormal', mu, sd)     → LogNormal
#   ('bernoulli', p)          → Bernoulli(p)
#   ('exponential', scale)    → Exponential(scale)
#   ('const', v)              → constant value

TIERS: Dict[str, dict] = {
    # ── Elite: consistently excellent, long tenure ────────────────────────
    "elite": {
        "fraction": 0.12,
        "score_mu": 88.0,
        "score_sd": 4.0,
        "features": {
            "on_time_delivery_rate":    ("beta", 9, 1.5),      # ~0.86 avg
            "project_completion_rate":  ("beta", 10, 1.5),     # ~0.87 avg
            "avg_quality_rating":       ("clip_normal", 4.6, 0.3),
            "quality_consistency":      ("beta", 9, 2),        # ~0.82 avg
            "avg_communication_rating": ("clip_normal", 4.7, 0.25),
            "avg_response_time":        ("exponential", 3),    # fast ~3h
            "avg_messages_per_project": ("poisson", 35),
            "dispute_rate":             ("beta", 1, 30),       # ~0.03
            "payment_delay_rate":       ("beta", 1, 40),       # ~0.02
            "revision_rate":            ("beta", 1.5, 12),     # ~0.11
            "total_projects":           ("poisson", 60),
            "total_value_handled":      ("lognormal", 10.5, 1),
            "avg_project_value":        ("lognormal", 8, 0.8),
            "account_age_days":         ("uniform", 600, 1500),
            "profile_completeness":     ("beta", 18, 2),       # ~0.90
            "is_verified":              ("bernoulli", 0.95),
            "avg_rating":               ("clip_normal", 4.7, 0.2),
            "high_value_project_ratio": ("beta", 6, 3),
        },
    },

    # ── Good: reliable with occasional lapses ─────────────────────────────
    "good": {
        "fraction": 0.25,
        "score_mu": 72.0,
        "score_sd": 6.0,
        "features": {
            "on_time_delivery_rate":    ("beta", 6, 2),
            "project_completion_rate":  ("beta", 7, 2),
            "avg_quality_rating":       ("clip_normal", 4.1, 0.5),
            "quality_consistency":      ("beta", 6, 3),
            "avg_communication_rating": ("clip_normal", 4.0, 0.5),
            "avg_response_time":        ("exponential", 8),
            "avg_messages_per_project": ("poisson", 22),
            "dispute_rate":             ("beta", 1.5, 15),
            "payment_delay_rate":       ("beta", 1.5, 20),
            "revision_rate":            ("beta", 2, 10),
            "total_projects":           ("poisson", 25),
            "total_value_handled":      ("lognormal", 9, 1.2),
            "avg_project_value":        ("lognormal", 7, 0.9),
            "account_age_days":         ("uniform", 200, 900),
            "profile_completeness":     ("beta", 10, 3),
            "is_verified":              ("bernoulli", 0.75),
            "avg_rating":               ("clip_normal", 4.1, 0.4),
            "high_value_project_ratio": ("beta", 3, 5),
        },
    },

    # ── Average: mediocre quality, moderate engagement ────────────────────
    "average": {
        "fraction": 0.30,
        "score_mu": 54.0,
        "score_sd": 7.0,
        "features": {
            "on_time_delivery_rate":    ("beta", 4, 3),
            "project_completion_rate":  ("beta", 4, 3),
            "avg_quality_rating":       ("clip_normal", 3.4, 0.6),
            "quality_consistency":      ("beta", 4, 4),
            "avg_communication_rating": ("clip_normal", 3.3, 0.7),
            "avg_response_time":        ("exponential", 14),
            "avg_messages_per_project": ("poisson", 14),
            "dispute_rate":             ("beta", 2, 10),
            "payment_delay_rate":       ("beta", 2, 12),
            "revision_rate":            ("beta", 3, 8),
            "total_projects":           ("poisson", 10),
            "total_value_handled":      ("lognormal", 7.5, 1.3),
            "avg_project_value":        ("lognormal", 6, 1),
            "account_age_days":         ("uniform", 60, 400),
            "profile_completeness":     ("beta", 5, 4),
            "is_verified":              ("bernoulli", 0.45),
            "avg_rating":               ("clip_normal", 3.4, 0.6),
            "high_value_project_ratio": ("beta", 2, 7),
        },
    },

    # ── Risky: unreliable, frequent disputes ──────────────────────────────
    "risky": {
        "fraction": 0.20,
        "score_mu": 36.0,
        "score_sd": 7.0,
        "features": {
            "on_time_delivery_rate":    ("beta", 2.5, 4),
            "project_completion_rate":  ("beta", 2.5, 4),
            "avg_quality_rating":       ("clip_normal", 2.7, 0.7),
            "quality_consistency":      ("beta", 2.5, 5),
            "avg_communication_rating": ("clip_normal", 2.6, 0.8),
            "avg_response_time":        ("exponential", 28),
            "avg_messages_per_project": ("poisson", 8),
            "dispute_rate":             ("beta", 4, 8),
            "payment_delay_rate":       ("beta", 4, 8),
            "revision_rate":            ("beta", 5, 7),
            "total_projects":           ("poisson", 6),
            "total_value_handled":      ("lognormal", 6, 1.3),
            "avg_project_value":        ("lognormal", 5, 1.1),
            "account_age_days":         ("uniform", 20, 200),
            "profile_completeness":     ("beta", 3, 5),
            "is_verified":              ("bernoulli", 0.20),
            "avg_rating":               ("clip_normal", 2.7, 0.7),
            "high_value_project_ratio": ("beta", 1.2, 8),
        },
    },

    # ── Poor / Adversarial: low quality, gaming the system ────────────────
    "poor": {
        "fraction": 0.13,
        "score_mu": 18.0,
        "score_sd": 6.0,
        "features": {
            "on_time_delivery_rate":    ("beta", 1.5, 6),
            "project_completion_rate":  ("beta", 1.5, 7),
            "avg_quality_rating":       ("clip_normal", 1.9, 0.7),
            "quality_consistency":      ("beta", 1.5, 7),
            "avg_communication_rating": ("clip_normal", 1.8, 0.8),
            "avg_response_time":        ("exponential", 48),
            "avg_messages_per_project": ("poisson", 3),
            "dispute_rate":             ("beta", 6, 5),
            "payment_delay_rate":       ("beta", 6, 5),
            "revision_rate":            ("beta", 7, 4),
            "total_projects":           ("poisson", 3),
            "total_value_handled":      ("lognormal", 5, 1.2),
            "avg_project_value":        ("lognormal", 4.5, 1),
            "account_age_days":         ("uniform", 5, 120),
            "profile_completeness":     ("beta", 2, 7),
            "is_verified":              ("bernoulli", 0.05),
            "avg_rating":               ("clip_normal", 1.9, 0.7),
            "high_value_project_ratio": ("beta", 1, 9),
        },
    },
}

FEATURE_CLIPS = {
    "on_time_delivery_rate":    (0.0, 1.0),
    "project_completion_rate":  (0.0, 1.0),
    "avg_quality_rating":       (1.0, 5.0),
    "quality_consistency":      (0.0, 1.0),
    "avg_communication_rating": (1.0, 5.0),
    "avg_response_time":        (0.5, 168.0),   # 30 min → 7 days
    "avg_messages_per_project": (0.0, 100.0),
    "dispute_rate":             (0.0, 1.0),
    "payment_delay_rate":       (0.0, 1.0),
    "revision_rate":            (0.0, 1.0),
    "total_projects":           (0.0, 500.0),
    "total_value_handled":      (0.0, 1e7),
    "avg_project_value":        (0.0, 1e6),
    "account_age_days":         (1.0, 3650.0),
    "profile_completeness":     (0.0, 1.0),
    "is_verified":              (0.0, 1.0),
    "avg_rating":               (1.0, 5.0),
    "high_value_project_ratio": (0.0, 1.0),
}


class TrustDataGenerator:
    """
    Realistic trust score data generator.

    Key change from v1
    ------------------
    Labels are now assigned per-archetype with independent noise —
    they are NOT derived algebraically from the feature matrix.
    This prevents circular learning and ensures the model learns
    genuine correlations rather than recovering an invented formula.
    """

    def __init__(self, n_samples: int = 3000, random_state: int = 42):
        self.n_samples = n_samples
        self.random_state = random_state
        np.random.seed(random_state)
        random.seed(random_state)

    # ── Public API ────────────────────────────────────────────────────────────

    def generate_training_data(self) -> Tuple[pd.DataFrame, pd.Series]:
        """
        Generate realistic training data covering the full trust spectrum.

        Returns
        -------
        X : pd.DataFrame  — 18 features
        y : pd.Series     — trust scores ∈ [0, 100], NOT derived from X
        """
        print(f"🔄 Generating {self.n_samples} realistic training samples across 5 tiers...")

        tier_frames = []
        tier_labels = []

        for tier_name, cfg in TIERS.items():
            n = max(1, int(self.n_samples * cfg["fraction"]))
            X_tier = self._sample_tier(cfg, n)
            # Labels: independent per-tier Gaussian, NOT derived from features
            y_tier = np.random.normal(cfg["score_mu"], cfg["score_sd"], n)
            y_tier = np.clip(y_tier, 0.0, 100.0)
            tier_frames.append(X_tier)
            tier_labels.append(pd.Series(y_tier, name="trust_score"))

        X = pd.concat(tier_frames, ignore_index=True)
        y = pd.concat(tier_labels, ignore_index=True)

        # Shuffle together so tiers are interleaved during training
        idx = np.random.permutation(len(X))
        X = X.iloc[idx].reset_index(drop=True)
        y = y.iloc[idx].reset_index(drop=True)

        print(f"✅ Generated {len(X)} samples with {len(X.columns)} features")
        print(f"   Trust Score Range : [{y.min():.1f}, {y.max():.1f}]")
        print(f"   Mean Trust Score  : {y.mean():.1f}")
        print(f"   Std Dev           : {y.std():.1f}")
        self._print_distribution(y)
        return X, y

    def generate_test_scenarios(self) -> pd.DataFrame:
        """Deterministic, hand-crafted test scenarios for evaluation."""
        scenarios = [
            # Elite freelancer
            dict(
                on_time_delivery_rate=0.96, project_completion_rate=0.98,
                avg_quality_rating=4.8, quality_consistency=0.92,
                avg_communication_rating=4.9, avg_response_time=2.5,
                avg_messages_per_project=35, dispute_rate=0.01,
                payment_delay_rate=0.01, revision_rate=0.08,
                total_projects=55, total_value_handled=55000.0,
                avg_project_value=1000.0, account_age_days=730,
                profile_completeness=1.0, is_verified=1,
                avg_rating=4.9, high_value_project_ratio=0.65,
                expected_score=91,
            ),
            # Good freelancer
            dict(
                on_time_delivery_rate=0.82, project_completion_rate=0.85,
                avg_quality_rating=4.0, quality_consistency=0.74,
                avg_communication_rating=3.9, avg_response_time=9.0,
                avg_messages_per_project=20, dispute_rate=0.06,
                payment_delay_rate=0.05, revision_rate=0.18,
                total_projects=22, total_value_handled=18000.0,
                avg_project_value=818.0, account_age_days=400,
                profile_completeness=0.80, is_verified=1,
                avg_rating=4.0, high_value_project_ratio=0.28,
                expected_score=74,
            ),
            # Average freelancer
            dict(
                on_time_delivery_rate=0.62, project_completion_rate=0.65,
                avg_quality_rating=3.2, quality_consistency=0.55,
                avg_communication_rating=3.1, avg_response_time=18.0,
                avg_messages_per_project=11, dispute_rate=0.14,
                payment_delay_rate=0.12, revision_rate=0.30,
                total_projects=9, total_value_handled=5000.0,
                avg_project_value=556.0, account_age_days=160,
                profile_completeness=0.60, is_verified=0,
                avg_rating=3.2, high_value_project_ratio=0.10,
                expected_score=52,
            ),
            # Risky freelancer
            dict(
                on_time_delivery_rate=0.40, project_completion_rate=0.45,
                avg_quality_rating=2.6, quality_consistency=0.35,
                avg_communication_rating=2.5, avg_response_time=32.0,
                avg_messages_per_project=6, dispute_rate=0.28,
                payment_delay_rate=0.25, revision_rate=0.50,
                total_projects=5, total_value_handled=1500.0,
                avg_project_value=300.0, account_age_days=60,
                profile_completeness=0.40, is_verified=0,
                avg_rating=2.6, high_value_project_ratio=0.04,
                expected_score=34,
            ),
            # New / unproven user
            dict(
                on_time_delivery_rate=0.0, project_completion_rate=0.0,
                avg_quality_rating=0.0, quality_consistency=0.0,
                avg_communication_rating=0.0, avg_response_time=24.0,
                avg_messages_per_project=0, dispute_rate=0.0,
                payment_delay_rate=0.0, revision_rate=0.0,
                total_projects=0, total_value_handled=0.0,
                avg_project_value=0.0, account_age_days=7,
                profile_completeness=0.60, is_verified=0,
                avg_rating=0.0, high_value_project_ratio=0.0,
                expected_score=25,
            ),
        ]
        return pd.DataFrame(scenarios)

    def add_categorical_corruption(
        self, X: pd.DataFrame, corruption_rate: float = 0.03
    ) -> pd.DataFrame:
        """
        Inject a small fraction of corrupted / outlier rows for robustness.
        Only numeric features are perturbed; integer features stay integer.
        """
        X_c = X.copy()
        n_corrupt = int(len(X_c) * corruption_rate)
        corrupt_idx = np.random.choice(len(X_c), n_corrupt, replace=False)

        for idx in corrupt_idx:
            cols = np.random.choice(X_c.columns.tolist(), size=3, replace=False)
            for col in cols:
                lo, hi = FEATURE_CLIPS.get(col, (0.0, 1.0))
                if col == "is_verified":
                    X_c.at[idx, col] = 1 - int(X_c.at[idx, col])
                elif col in ("avg_quality_rating", "avg_communication_rating", "avg_rating"):
                    X_c.at[idx, col] = float(np.random.uniform(1.0, 5.0))
                elif col == "total_projects":
                    X_c.at[idx, col] = int(np.random.randint(0, 100))
                else:
                    X_c.at[idx, col] = float(np.random.uniform(lo, hi))

        return X_c

    def save_data(self, X: pd.DataFrame, y: pd.Series, filepath: str) -> None:
        """Save to CSV."""
        data = X.copy()
        data["trust_score"] = y.values
        data.to_csv(filepath, index=False)
        print(f"💾 Saved {len(data)} training samples → {filepath}")

    # ── Private helpers ───────────────────────────────────────────────────────

    def _sample_tier(self, cfg: dict, n: int) -> pd.DataFrame:
        """Sample n rows for one tier using per-feature distributions."""
        rows: Dict[str, np.ndarray] = {}
        for feat, dist_spec in cfg["features"].items():
            kind = dist_spec[0]
            if kind == "beta":
                vals = np.random.beta(dist_spec[1], dist_spec[2], n)
            elif kind == "clip_normal":
                vals = np.random.normal(dist_spec[1], dist_spec[2], n)
            elif kind == "uniform":
                vals = np.random.uniform(dist_spec[1], dist_spec[2], n)
            elif kind == "poisson":
                vals = np.random.poisson(dist_spec[1], n).astype(float)
            elif kind == "lognormal":
                vals = np.random.lognormal(dist_spec[1], dist_spec[2], n)
            elif kind == "bernoulli":
                vals = np.random.binomial(1, dist_spec[1], n).astype(float)
            elif kind == "exponential":
                vals = np.random.exponential(dist_spec[1], n)
            elif kind == "const":
                vals = np.full(n, dist_spec[1], dtype=float)
            else:
                raise ValueError(f"Unknown distribution: {kind}")

            # Clip to valid range
            lo, hi = FEATURE_CLIPS.get(feat, (-1e9, 1e9))
            rows[feat] = np.clip(vals, lo, hi)

        return pd.DataFrame(rows)

    @staticmethod
    def _print_distribution(y: pd.Series) -> None:
        """Print score-band counts for quick sanity check."""
        bands = [(0, 20), (20, 40), (40, 60), (60, 80), (80, 101)]
        labels = ["Poor [0-20]", "Risky [20-40]", "Average [40-60]",
                  "Good [60-80]", "Elite [80-100]"]
        print("   Score distribution:")
        for (lo, hi), lbl in zip(bands, labels):
            cnt = int(((y >= lo) & (y < hi)).sum())
            bar = "█" * (cnt // 10)
            print(f"     {lbl:18s}: {cnt:5d}  {bar}")


# ── Standalone entry-point ────────────────────────────────────────────────────
if __name__ == "__main__":
    import os

    gen = TrustDataGenerator(n_samples=3000)
    X, y = gen.generate_training_data()
    X = gen.add_categorical_corruption(X, corruption_rate=0.03)

    data_dir = os.path.join(os.path.dirname(__file__), "..", "..", "data")
    os.makedirs(data_dir, exist_ok=True)

    gen.save_data(X, y, os.path.join(data_dir, "trust_training_data.csv"))

    scenarios = gen.generate_test_scenarios()
    scenarios.to_csv(os.path.join(data_dir, "test_scenarios.csv"), index=False)
    print(f"💾 Saved test scenarios → {os.path.join(data_dir, 'test_scenarios.csv')}")
    print("\n✅ Data generation complete!")
    print(f"   Training samples : {len(X)}")
    print(f"   Features         : {len(X.columns)}")
    print(f"   Test scenarios   : {len(scenarios)}")
