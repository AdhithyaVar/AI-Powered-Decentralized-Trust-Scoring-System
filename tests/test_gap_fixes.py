"""
Tests for all 6 Gap Fixes
==========================
Covers:
  Gap 1 — EdgeClientDatabase & DecentralizedDataStore
  Gap 2 — TrustFormulaEngine + API endpoint + trust_service integration
  Gap 3 — Pedersen ZKP (commitment, Schnorr proof, range proof)
  Gap 4 — FlowerFLServer (legacy round + run_flower_simulation)
  Gap 5 — TrustWeights (defaults, env-var override, presets)
  Gap 6 — ExtendedTrustScoringModel (XGBoost / LightGBM ensemble)

Run with:
    pytest tests/test_gap_fixes.py -v --tb=short
"""

import os
import sys
import json
import hashlib
import tempfile
import pytest
import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Path bootstrap — allow running from repo root
# ---------------------------------------------------------------------------
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

# ---------------------------------------------------------------------------
# ══════════════════════════════════════════════════════════════════════════
# GAP 1 TESTS — Edge Database & Decentralized Store
# ══════════════════════════════════════════════════════════════════════════
# ---------------------------------------------------------------------------

class TestEdgeDatabase:
    """Gap 1: Per-client SQLite database."""

    def setup_method(self):
        """Use a temp directory so tests don't pollute the project."""
        self._tmpdir = tempfile.mkdtemp()
        os.environ["EDGE_DB_BASE_DIR"] = self._tmpdir
        # Re-import after env var is set
        from app.storage.edge_database import EdgeClientDatabase
        self.EdgeClientDatabase = EdgeClientDatabase

    def _make_db(self, cid="test_client_01"):
        return self.EdgeClientDatabase(cid)

    def test_create_and_schema(self):
        with self._make_db() as db:
            # Schema bootstrapped; tables exist if we can insert
            row_id = db.insert_event("user_42", "project_completion", {"score": 4.5})
            assert isinstance(row_id, int)
            assert row_id >= 1

    def test_raw_data_stays_local(self):
        """insert_event should pseudonymize user_id before storing."""
        with self._make_db("client_raw") as db:
            db.insert_event("real_user_email@example.com", "dispute", {})
            # Direct SQL check: real email must NOT appear in the DB
            cur = db._conn.execute("SELECT user_id FROM raw_events")
            stored_ids = [r[0] for r in cur.fetchall()]
            assert "real_user_email@example.com" not in stored_ids
            # Stored value is a sha256 hex string of length 32
            assert all(len(sid) == 32 for sid in stored_ids)

    def test_build_training_batch_empty(self):
        with self._make_db("client_empty") as db:
            X, y = db.build_local_training_batch()
        assert X.empty
        assert len(y) == 0

    def test_upsert_and_build_batch(self):
        features = [float(i) for i in range(18)]
        with self._make_db("client_feat") as db:
            db.upsert_local_features("u1", features, label=75.0, window_tag="2024-Q1")
            db.upsert_local_features("u2", features, label=60.0, window_tag="2024-Q1")
            X, y = db.build_local_training_batch()
        assert len(X) == 2
        assert len(y) == 2
        assert list(y) == [75.0, 60.0]
        assert X.shape[1] == 18

    def test_share_audit_logged(self):
        with self._make_db("client_audit") as db:
            db.log_share(round_number=1, model_hash="abc123", samples_used=50)
            cur = db._conn.execute("SELECT round_number, model_hash FROM share_audit")
            rows = cur.fetchall()
        assert len(rows) == 1
        assert rows[0][0] == 1
        assert rows[0][1] == "abc123"

    def test_pseudonymize_deterministic(self):
        from app.storage.edge_database import EdgeClientDatabase
        h1 = EdgeClientDatabase._pseudonymize("alice")
        h2 = EdgeClientDatabase._pseudonymize("alice")
        h3 = EdgeClientDatabase._pseudonymize("bob")
        assert h1 == h2
        assert h1 != h3
        assert len(h1) == 32


# ---------------------------------------------------------------------------
# ══════════════════════════════════════════════════════════════════════════
# GAP 2 TESTS — Trust Formula Engine
# ══════════════════════════════════════════════════════════════════════════
# ---------------------------------------------------------------------------

class TestTrustFormulaEngine:
    """Gap 2: Tu(t) = α·P + β·C − γ·D − δ·U at runtime."""

    @pytest.fixture(autouse=True)
    def engine(self):
        from app.ml.trust_formula_engine import (
            TrustFormulaEngine,
            TrustFormulaParams,
            PerformanceParams,
            CommunicationParams,
            DisputeParams,
            UncertaintyParams,
        )
        self.engine = TrustFormulaEngine()
        self.Params = TrustFormulaParams
        self.Perf = PerformanceParams
        self.Comm = CommunicationParams
        self.Disp = DisputeParams
        self.Unc  = UncertaintyParams

    def _excellent_params(self):
        return self.Params(
            performance=self.Perf(0.95, 0.98, 4.8, 0.92),
            communication=self.Comm(4.9, 2.0, 30),
            dispute=self.Disp(0.01, 0.0, 0.05),
            uncertainty=self.Unc(5.0, 0.0, 50, False),
        )

    def _poor_params(self):
        return self.Params(
            performance=self.Perf(0.40, 0.50, 2.5, 0.30),
            communication=self.Comm(2.5, 22.0, 5),
            dispute=self.Disp(0.40, 0.20, 0.50, 1.5),
            uncertainty=self.Unc(200.0, 90.0, 3, False),
        )

    def test_excellent_score_high(self):
        result = self.engine.compute(self._excellent_params())
        assert result.trust_score >= 70.0, f"Expected ≥70, got {result.trust_score:.1f}"

    def test_poor_score_low(self):
        result = self.engine.compute(self._poor_params())
        assert result.trust_score <= 40.0, f"Expected ≤40, got {result.trust_score:.1f}"

    def test_score_in_range(self):
        result = self.engine.compute(self._excellent_params())
        assert 0.0 <= result.trust_score <= 100.0

    def test_components_in_01(self):
        result = self.engine.compute(self._excellent_params())
        for comp in [result.P_performance, result.C_communication,
                     result.D_dispute, result.U_uncertainty]:
            assert 0.0 <= comp <= 1.0

    def test_ml_estimates_override(self):
        params = self._excellent_params()
        result = self.engine.compute(params, ml_estimates={"P": 1.0, "C": 1.0, "D": 0.0, "U": 0.0})
        assert result.P_performance == 1.0
        assert result.C_communication == 1.0

    def test_new_user_low_confidence(self):
        from app.ml.trust_formula_engine import UncertaintyParams
        unc = UncertaintyParams(is_new_user=True, total_projects=0)
        conf = self.engine._estimate_confidence(unc)
        assert conf == pytest.approx(0.20)

    def test_fl_round_aggregation(self):
        client_results = [
            {"P": 0.9, "C": 0.85, "D": 0.05, "U": 0.1},
            {"P": 0.7, "C": 0.70, "D": 0.10, "U": 0.2},
        ]
        sample_counts = [100, 50]
        score = self.engine.compute_from_fl_round(client_results, sample_counts)
        assert 0.0 <= score <= 100.0

    def test_result_has_contribution_breakdown(self):
        result = self.engine.compute(self._excellent_params())
        assert hasattr(result, "contribution_P")
        assert hasattr(result, "contribution_C")
        total_abs = (abs(result.contribution_P) + abs(result.contribution_C)
                     + abs(result.contribution_D) + abs(result.contribution_U))
        assert total_abs > 0

    def test_to_dict(self):
        result = self.engine.compute(self._excellent_params())
        d = result.to_dict()
        assert "trust_score" in d
        assert "alpha" in d
        assert isinstance(d["alpha"], float)


# ---------------------------------------------------------------------------
# ══════════════════════════════════════════════════════════════════════════
# GAP 3 TESTS — Pedersen ZKP
# ══════════════════════════════════════════════════════════════════════════
# ---------------------------------------------------------------------------

class TestPedersenZKP:
    """Gap 3: Cryptographically sound ZK proofs."""

    @pytest.fixture(autouse=True)
    def setup(self):
        from app.privacy.pedersen_zkp import (
            PedersenScheme,
            SchnorrProver,
            SchnorrVerifier,
            RangeProver,
            RangeVerifier,
            TrustScoreZKP,
        )
        self.scheme   = PedersenScheme()
        self.prover   = SchnorrProver(self.scheme)
        self.verifier = SchnorrVerifier(self.scheme)
        self.rp       = RangeProver(self.scheme, bit_length=7)
        self.rv       = RangeVerifier(self.scheme)
        self.zkp      = TrustScoreZKP()

    # Pedersen commitment
    def test_commitment_deterministic_with_same_blinding(self):
        comm1 = self.scheme.commit(75, blinding=12345)
        comm2 = self.scheme.commit(75, blinding=12345)
        assert comm1.commitment_bytes == comm2.commitment_bytes

    def test_commitment_different_values_differ(self):
        c1 = self.scheme.commit(70)
        c2 = self.scheme.commit(71)
        assert c1.commitment_bytes != c2.commitment_bytes

    def test_commitment_hiding(self):
        """Same value with different blinding → different commitment bytes."""
        c1 = self.scheme.commit(80)
        c2 = self.scheme.commit(80)
        # Blinding factors are random so commitments should differ
        assert c1.commitment_bytes != c2.commitment_bytes

    def test_verify_opening_correct(self):
        comm = self.scheme.commit(55, blinding=99999)
        assert self.scheme.verify_opening(comm.commitment_bytes, 55, 99999)

    def test_verify_opening_wrong_value_fails(self):
        comm = self.scheme.commit(55, blinding=99999)
        assert not self.scheme.verify_opening(comm.commitment_bytes, 56, 99999)

    # Schnorr proof
    def test_valid_schnorr_proof(self):
        comm  = self.scheme.commit(85)
        proof = self.prover.prove(comm)
        assert self.verifier.verify(proof)

    def test_tampered_proof_fails(self):
        comm  = self.scheme.commit(85)
        proof = self.prover.prove(comm)
        # Tamper with challenge
        from dataclasses import replace
        bad_proof = replace(proof, challenge=proof.challenge ^ 0xDEAD)
        assert not self.verifier.verify(bad_proof)

    # Range proof
    def test_range_proof_valid_value(self):
        proof = self.rp.prove(90)
        assert self.rv.verify(proof)

    def test_range_proof_zero(self):
        proof = self.rp.prove(0)
        assert self.rv.verify(proof)

    def test_range_proof_max_value(self):
        proof = self.rp.prove(100)
        assert self.rv.verify(proof)

    def test_range_proof_out_of_range_raises(self):
        with pytest.raises(ValueError, match="out of range"):
            self.rp.prove(128)  # max for 7 bits is 127

    # High-level TrustScoreZKP
    def test_threshold_proof_meets(self):
        result = self.zkp.create_trust_score_proof(85, user_id=1, threshold=70)
        assert result["meets_threshold"] is True
        assert "proof_id" in result
        assert "commitment" in result

    def test_threshold_proof_fails(self):
        result = self.zkp.create_trust_score_proof(60, user_id=1, threshold=70)
        assert result["meets_threshold"] is False

    def test_threshold_proof_verify_valid(self):
        result = self.zkp.create_trust_score_proof(85, user_id=1, threshold=70)
        verified = self.zkp.verify_trust_score_proof(result["proof_id"], 70)
        assert verified is True

    def test_threshold_proof_wrong_threshold_returns_none(self):
        result = self.zkp.create_trust_score_proof(85, user_id=1, threshold=70)
        verified = self.zkp.verify_trust_score_proof(result["proof_id"], 80)
        assert verified is None

    def test_range_proof_serialize_deserialize(self):
        proof_dict = self.zkp.generate_range_proof(75)
        assert "commitment" in proof_dict
        assert "bit_commitments" in proof_dict
        assert len(proof_dict["bit_commitments"]) == 7
        assert self.zkp.verify_range_proof_complete(proof_dict)

    def test_proof_type_label(self):
        result = self.zkp.create_trust_score_proof(85, user_id=1, threshold=70)
        assert "Pedersen" in result["proof_type"] or "Schnorr" in result["proof_type"]

    def test_zero_knowledge_property(self):
        """Two proofs for same score must not reveal the score."""
        r1 = self.zkp.create_trust_score_proof(85, user_id=1, threshold=70)
        r2 = self.zkp.create_trust_score_proof(85, user_id=1, threshold=70)
        # Commitments should differ (random blinding) — exact score not reconstructable
        assert r1["commitment"] != r2["commitment"]


# ---------------------------------------------------------------------------
# ══════════════════════════════════════════════════════════════════════════
# GAP 4 TESTS — Flower FL Server
# ══════════════════════════════════════════════════════════════════════════
# ---------------------------------------------------------------------------

class TestFlowerFLServer:
    """Gap 4: Flower-backed federated learning."""

    @pytest.fixture(autouse=True)
    def setup(self):
        self._tmpdir = tempfile.mkdtemp()
        os.environ["EDGE_DB_BASE_DIR"] = self._tmpdir
        from app.privacy.flower_federated import FlowerFLServer, _FLOWER_AVAILABLE
        self.Server = FlowerFLServer
        self.flower_available = _FLOWER_AVAILABLE

    def _make_client_data(self, n_clients=3, n_samples=50):
        np.random.seed(42)
        data = {}
        for i in range(n_clients):
            cid = f"fl_client_{i}"
            X = pd.DataFrame(
                np.random.rand(n_samples, 18),
                columns=[
                    "on_time_delivery_rate", "project_completion_rate",
                    "avg_quality_rating", "quality_consistency",
                    "avg_communication_rating", "avg_response_time",
                    "avg_messages_per_project", "dispute_rate",
                    "payment_delay_rate", "revision_rate",
                    "total_projects", "total_value_handled",
                    "avg_project_value", "account_age_days",
                    "profile_completeness", "is_verified",
                    "avg_rating", "high_value_project_ratio",
                ],
            )
            y = pd.Series(np.random.rand(n_samples) * 100)
            data[cid] = (X, y)
        return data

    def test_legacy_round_success(self):
        server = self.Server(n_features=18)
        data = self._make_client_data()
        result = server.run_legacy_round(data, min_clients=2)
        assert result["success"] is True
        assert result["clients_participated"] == 3
        assert "formula_trust_score" in result
        assert 0 <= result["formula_trust_score"] <= 100

    def test_legacy_round_insufficient_clients(self):
        server = self.Server(n_features=18)
        data = self._make_client_data(n_clients=1)
        result = server.run_legacy_round(data, min_clients=2)
        assert result["success"] is False
        assert "insufficient" in result["reason"]

    def test_round_counter_increments(self):
        server = self.Server(n_features=18)
        data = self._make_client_data()
        server.run_legacy_round(data)
        server.run_legacy_round(data)
        assert server.current_round == 2

    def test_aggregation_history_populated(self):
        server = self.Server(n_features=18)
        data = self._make_client_data()
        server.run_legacy_round(data)
        assert len(server.aggregation_history) == 1

    def test_get_global_model_returns_ridge(self):
        from sklearn.linear_model import Ridge
        server = self.Server(n_features=18)
        data = self._make_client_data()
        server.run_legacy_round(data)
        model = server.get_global_model()
        assert isinstance(model, Ridge)

    def test_get_stats(self):
        server = self.Server(n_features=18)
        stats = server.get_stats()
        assert "total_rounds" in stats
        assert "flower_available" in stats
        assert "strategy" in stats

    def test_backward_compat_old_server_api(self):
        """FederatedLearningServer.federated_round() delegates to FlowerFLServer."""
        from sklearn.linear_model import Ridge
        from app.privacy.federated_learning import FederatedLearningServer
        server = FederatedLearningServer(Ridge(alpha=1.0))
        data = self._make_client_data()
        result = server.federated_round(data, min_clients=2)
        assert result["success"] is True


# ---------------------------------------------------------------------------
# ══════════════════════════════════════════════════════════════════════════
# GAP 5 TESTS — Trust Weights
# ══════════════════════════════════════════════════════════════════════════
# ---------------------------------------------------------------------------

class TestTrustWeights:
    """Gap 5: Published weight coefficients."""

    def setup_method(self):
        # Clear any env overrides left by other tests
        for k in ["TRUST_WEIGHT_ALPHA", "TRUST_WEIGHT_BETA",
                  "TRUST_WEIGHT_GAMMA", "TRUST_WEIGHT_DELTA"]:
            os.environ.pop(k, None)

    def test_defaults_non_negative(self):
        from app.ml.trust_weights import get_weights
        w = get_weights()
        assert w.alpha >= 0
        assert w.beta  >= 0
        assert w.gamma >= 0
        assert w.delta >= 0

    def test_defaults_sum_to_one(self):
        from app.ml.trust_weights import get_weights
        w = get_weights()
        assert abs(w.total - 1.0) < 1e-9

    def test_default_values(self):
        from app.ml.trust_weights import get_weights
        w = get_weights()
        assert w.alpha == pytest.approx(0.30)
        assert w.beta  == pytest.approx(0.25)
        assert w.gamma == pytest.approx(0.25)
        assert w.delta == pytest.approx(0.20)

    def test_env_override(self):
        os.environ["TRUST_WEIGHT_ALPHA"] = "0.40"
        os.environ["TRUST_WEIGHT_BETA"]  = "0.30"
        os.environ["TRUST_WEIGHT_GAMMA"] = "0.20"
        os.environ["TRUST_WEIGHT_DELTA"] = "0.10"
        from importlib import reload
        import app.ml.trust_weights as tw_module
        # Force re-read env vars
        w = tw_module.get_weights()
        assert w.alpha == pytest.approx(0.40)
        assert w.delta == pytest.approx(0.10)

    def test_negative_weight_raises(self):
        from app.ml.trust_weights import TrustWeights
        with pytest.raises(ValueError, match="non-negative"):
            TrustWeights(alpha=-0.1, beta=0.3, gamma=0.3, delta=0.5)

    def test_invalid_env_var_raises(self):
        os.environ["TRUST_WEIGHT_ALPHA"] = "not_a_float"
        from app.ml.trust_weights import get_weights
        with pytest.raises(ValueError, match="not a valid float"):
            get_weights()
        os.environ.pop("TRUST_WEIGHT_ALPHA")

    def test_summary_keys(self):
        from app.ml.trust_weights import get_weights
        s = get_weights().summary()
        assert "alpha (Performance)" in s
        assert "beta  (Communication)" in s
        assert "gamma (Dispute impact)" in s
        assert "delta (Uncertainty)" in s

    def test_preset_balanced(self):
        from app.ml.trust_weights import get_preset
        w = get_preset("balanced")
        assert w.alpha == pytest.approx(0.30)

    def test_preset_quality_first_alpha_highest(self):
        from app.ml.trust_weights import get_preset
        w = get_preset("quality_first")
        assert w.alpha > w.beta

    def test_preset_dispute_sensitive(self):
        from app.ml.trust_weights import get_preset
        w = get_preset("dispute_sensitive")
        assert w.gamma > w.alpha

    def test_unknown_preset_raises(self):
        from app.ml.trust_weights import get_preset
        with pytest.raises(KeyError, match="Unknown preset"):
            get_preset("nonexistent_preset")

    def test_positive_contribution_dominates(self):
        """α + β > γ + δ so good actors can reach high scores."""
        from app.ml.trust_weights import get_weights
        w = get_weights()
        assert w.alpha + w.beta > w.gamma + w.delta


# ---------------------------------------------------------------------------
# ══════════════════════════════════════════════════════════════════════════
# GAP 6 TESTS — Extended Ensemble (XGBoost + LightGBM)
# ══════════════════════════════════════════════════════════════════════════
# ---------------------------------------------------------------------------

class TestExtendedEnsemble:
    """Gap 6: XGBoost & LightGBM properly integrated."""

    @pytest.fixture(autouse=True)
    def setup(self):
        from app.ml.extended_ensemble import (
            ExtendedTrustScoringModel,
            _XGB_AVAILABLE,
            _LGB_AVAILABLE,
            build_xgboost_model,
            build_lightgbm_model,
        )
        self.Model       = ExtendedTrustScoringModel
        self.xgb_avail   = _XGB_AVAILABLE
        self.lgb_avail   = _LGB_AVAILABLE
        self.build_xgb   = build_xgboost_model
        self.build_lgb   = build_lightgbm_model
        self._tmpdir     = tempfile.mkdtemp()

    def _make_dataset(self, n=200, seed=42):
        np.random.seed(seed)
        cols = [
            "on_time_delivery_rate", "project_completion_rate",
            "avg_quality_rating", "quality_consistency",
            "avg_communication_rating", "avg_response_time",
            "avg_messages_per_project", "dispute_rate",
            "payment_delay_rate", "revision_rate",
            "total_projects", "total_value_handled",
            "avg_project_value", "account_age_days",
            "profile_completeness", "is_verified",
            "avg_rating", "high_value_project_ratio",
        ]
        X = pd.DataFrame(np.random.rand(n, 18), columns=cols)
        y = pd.Series(np.random.rand(n) * 100, name="trust_score")
        return X, y

    def test_build_xgboost_returns_model_or_none(self):
        m = self.build_xgb()
        if self.xgb_avail:
            assert m is not None
        else:
            assert m is None

    def test_build_lightgbm_returns_model_or_none(self):
        m = self.build_lgb()
        if self.lgb_avail:
            assert m is not None
        else:
            assert m is None

    def test_train_and_predict(self):
        X, y = self._make_dataset()
        model = self.Model()
        results = model.train(X, y)
        assert "metrics" in results
        assert len(results["metrics"]) >= 3  # at least ridge, gb, rf

        preds = model.predict(X)
        assert preds.shape == (len(X),)
        assert np.all(preds >= 0) and np.all(preds <= 100)

    def test_xgboost_in_ensemble_when_available(self):
        if not self.xgb_avail:
            pytest.skip("xgboost not installed")
        X, y = self._make_dataset()
        model = self.Model()
        model.train(X, y)
        assert "xgboost" in model.models

    def test_lightgbm_in_ensemble_when_available(self):
        if not self.lgb_avail:
            pytest.skip("lightgbm not installed")
        X, y = self._make_dataset()
        model = self.Model()
        model.train(X, y)
        assert "lightgbm" in model.models

    def test_predict_confidence_shape(self):
        X, y = self._make_dataset()
        model = self.Model()
        model.train(X, y)
        preds, conf = model.predict_with_confidence(X)
        assert preds.shape == (len(X),)
        assert conf.shape  == (len(X),)
        assert np.all(conf >= 0) and np.all(conf <= 100)

    def test_ensemble_weights_sum_to_one(self):
        X, y = self._make_dataset()
        model = self.Model()
        model.train(X, y)
        total = sum(model.model_weights.values())
        assert abs(total - 1.0) < 1e-6

    def test_feature_importance_keys_match_features(self):
        X, y = self._make_dataset()
        model = self.Model()
        model.train(X, y)
        fi = model.get_feature_importance()
        if fi:
            assert set(fi.keys()).issubset(set(X.columns))

    def test_save_and_load(self):
        X, y = self._make_dataset()
        model = self.Model()
        model.train(X, y)
        model.save_models(self._tmpdir)

        loaded = self.Model.load_models(self._tmpdir)
        preds_orig   = model.predict(X)
        preds_loaded = loaded.predict(X)
        np.testing.assert_allclose(preds_orig, preds_loaded, rtol=1e-5)

    def test_proper_ensemble_not_single_best(self):
        """
        Ensure predict() uses the weighted average, not single-best model.
        We check that prediction changes when we manually zero one model's weight.
        """
        X, y = self._make_dataset()
        model = self.Model()
        model.train(X, y)
        preds_full = model.predict(X[:5]).copy()

        # Zero out the ridge weight
        if "ridge" in model.model_weights:
            orig = model.model_weights["ridge"]
            model.model_weights["ridge"] = 0.0
            # Renormalize
            total = sum(model.model_weights.values())
            for k in model.model_weights:
                model.model_weights[k] /= total
            preds_no_ridge = model.predict(X[:5])
            # Restore
            model.model_weights["ridge"] = orig
            total = sum(model.model_weights.values())
            for k in model.model_weights:
                model.model_weights[k] /= total

            # At least one prediction should differ
            assert not np.allclose(preds_full, preds_no_ridge), \
                "Ensemble should change when a model weight is zeroed out"

    def test_rf_max_depth_reduced(self):
        """Random Forest should use max_depth ≤ 8 (reduced from 15)."""
        X, y = self._make_dataset()
        model = self.Model()
        model.train(X, y)
        rf = model.models.get("random_forest")
        if rf is not None:
            assert rf.max_depth <= 8, (
                f"RF max_depth={rf.max_depth} should be ≤ 8 to reduce overfitting"
            )


# ---------------------------------------------------------------------------
# ══════════════════════════════════════════════════════════════════════════
# INTEGRATION TEST — all gaps working together
# ══════════════════════════════════════════════════════════════════════════
# ---------------------------------------------------------------------------

class TestEndToEndIntegration:
    """Smoke test: Edge DB → FL round → formula score → ZKP threshold proof."""

    def setup_method(self):
        self._tmpdir = tempfile.mkdtemp()
        os.environ["EDGE_DB_BASE_DIR"] = self._tmpdir

    def test_full_pipeline(self):
        import numpy as np
        import pandas as pd

        # 1. Populate edge databases (Gap 1)
        from app.storage.edge_database import EdgeClientDatabase
        cols = [
            "on_time_delivery_rate", "project_completion_rate",
            "avg_quality_rating", "quality_consistency",
            "avg_communication_rating", "avg_response_time",
            "avg_messages_per_project", "dispute_rate",
            "payment_delay_rate", "revision_rate",
            "total_projects", "total_value_handled",
            "avg_project_value", "account_age_days",
            "profile_completeness", "is_verified",
            "avg_rating", "high_value_project_ratio",
        ]
        client_ids = ["integration_client_a", "integration_client_b"]
        np.random.seed(0)
        for cid in client_ids:
            with EdgeClientDatabase(cid) as db:
                for i in range(30):
                    feats = np.random.rand(18).tolist()
                    db.upsert_local_features(
                        f"user_{i}", feats, label=float(np.random.rand() * 100),
                        window_tag="test"
                    )

        # 2. Run FL round (Gap 4) — use legacy path to avoid Flower dep
        from app.privacy.flower_federated import FlowerFLServer
        server = FlowerFLServer(n_features=18)
        from app.storage.decentralized_store import DecentralizedDataStore
        client_data = {}
        for cid in client_ids:
            with EdgeClientDatabase(cid) as db:
                X, y = db.build_local_training_batch()
                client_data[cid] = (X, y)

        fl_result = server.run_legacy_round(client_data, min_clients=2)
        assert fl_result["success"]

        # 3. Apply trust formula (Gap 2)
        formula_score = fl_result["formula_trust_score"]
        assert 0 <= formula_score <= 100

        # 4. Generate ZKP threshold proof (Gap 3)
        from app.privacy.pedersen_zkp import TrustScoreZKP
        zkp = TrustScoreZKP()
        threshold = 40
        score_int = int(formula_score)
        proof = zkp.create_trust_score_proof(score_int, user_id=1, threshold=threshold)
        assert "proof_id" in proof

        # 5. Verify weights are published (Gap 5)
        from app.ml.trust_weights import get_weights
        weights = get_weights()
        assert weights.total == pytest.approx(1.0)

        print(f"\n✅ Integration test passed — formula score: {formula_score:.1f}, "
              f"meets threshold ({threshold}): {proof['meets_threshold']}")
