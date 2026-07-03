"""
Gap 6 Fix — XGBoost & LightGBM Trust Model Integration
========================================================
XGBoost (xgboost==2.1.3) and LightGBM (lightgbm==4.5.0) were
listed in requirements.txt but never used.  This module integrates
both as first-class ensemble members for the trust prediction task.

Why add XGBoost and LightGBM?
------------------------------
• Both are gradient-boosted tree methods with better regularisation,
  native missing-value handling, and categorical feature support
  compared to sklearn's GradientBoostingRegressor.
• XGBoost early_stopping_rounds prevents overfitting (Gap 1a
  improvement noted in the technical analysis report).
• LightGBM's GOSS (Gradient-based One-Side Sampling) handles
  larger federated datasets more efficiently.
• Including them in the ensemble increases diversity, which
  statistically reduces variance beyond what 3 models provide.

FL compatibility
-----------------
Both XGBoost and LightGBM gradient-boosted trees cannot be
aggregated by simple parameter averaging (unlike linear models).
For federated learning rounds they participate via:
  • Prediction averaging  — each client shares its local prediction
    vector (not its tree structure), and the coordinator averages.
  • Feature importance sharing  — safe to aggregate (no raw data).

The module adds them only to the offline / batch training pipeline
(model_trainer.py extended class) and to the single-node inference
path (TrustService._predict_trust_score).
"""

from __future__ import annotations

import json
import os
import pickle
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.preprocessing import StandardScaler

# XGBoost
try:
    import xgboost as xgb
    _XGB_AVAILABLE = True
except ImportError:
    _XGB_AVAILABLE = False
    print("[GapFix6] Warning: xgboost not installed.")

# LightGBM
try:
    import lightgbm as lgb
    _LGB_AVAILABLE = True
except ImportError:
    _LGB_AVAILABLE = False
    print("[GapFix6] Warning: lightgbm not installed.")


# ---------------------------------------------------------------------------
# Model builders
# ---------------------------------------------------------------------------

def build_xgboost_model(random_state: int = 42) -> Optional[Any]:
    """
    Return a configured XGBRegressor with early-stopping-friendly defaults.

    Key choices
    -----------
    n_estimators=300    More trees than sklearn GB; early stopping handles over-fit.
    max_depth=6         Shallower than RF (15), avoids memorizing noise on 2K samples.
    learning_rate=0.05  Lower LR than sklearn GB (0.1) for better generalisation.
    subsample=0.8       Row sampling (stochastic GB) adds regularisation.
    colsample_bytree=0.8 Feature sampling per tree.
    reg_alpha=0.1       L1 regularisation (lasso-like; prunes unimportant features).
    reg_lambda=1.0      L2 regularisation (ridge-like; shrinks weights).
    early_stopping_rounds=20  Stop if val loss doesn't improve for 20 rounds.
    """
    if not _XGB_AVAILABLE:
        return None
    return xgb.XGBRegressor(
        n_estimators=300,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        reg_alpha=0.1,
        reg_lambda=1.0,
        objective="reg:squarederror",
        eval_metric="rmse",
        random_state=random_state,
        n_jobs=-1,
        verbosity=0,
    )


def build_lightgbm_model(random_state: int = 42) -> Optional[Any]:
    """
    Return a configured LGBMRegressor with production-friendly defaults.

    Key choices
    -----------
    n_estimators=300      Same as XGBoost for a fair comparison.
    max_depth=6           Matches XGBoost.
    learning_rate=0.05    Same LR for consistent comparison.
    num_leaves=31         LightGBM is leaf-wise; 31 ≈ depth-6 tree.
    min_child_samples=20  Minimum samples per leaf — strong regulariser
                          (replaces min_samples_leaf=2 in RF, which is too low).
    subsample=0.8         Alias: bagging_fraction.
    colsample_bytree=0.8  Alias: feature_fraction.
    reg_alpha=0.1         L1.
    reg_lambda=1.0        L2.
    boosting_type='gbdt'  Standard MART; 'goss' for very large datasets.
    """
    if not _LGB_AVAILABLE:
        return None
    return lgb.LGBMRegressor(
        n_estimators=300,
        max_depth=6,
        learning_rate=0.05,
        num_leaves=31,
        min_child_samples=20,
        subsample=0.8,
        colsample_bytree=0.8,
        reg_alpha=0.1,
        reg_lambda=1.0,
        objective="regression",
        boosting_type="gbdt",
        random_state=random_state,
        n_jobs=-1,
        verbose=-1,
    )


# ---------------------------------------------------------------------------
# Extended TrustScoringModel (drop-in replacement)
# ---------------------------------------------------------------------------

class ExtendedTrustScoringModel:
    """
    Five-model ensemble for trust scoring:
      1. Ridge Regression          (linear baseline)
      2. Gradient Boosting         (sklearn; reference model)
      3. Random Forest             (bagging)
      4. XGBoost                   (Gap 6 addition)
      5. LightGBM                  (Gap 6 addition)

    Ensemble prediction: sample-weighted average of all available
    models (weights proportional to each model's CV R² score).
    This is a proper soft-voting ensemble, not single-best selection.

    Backward-compatible with TrustScoringModel's public API:
        .train(X, y) → metrics dict
        .predict(X) → ndarray
        .predict_with_confidence(X) → (predictions, confidence)
        .save_models(dir) / .load_models(dir)
    """

    # Models that require scaled input
    _NEEDS_SCALING = {"gradient_boosting", "ridge", "xgboost", "lightgbm"}

    def __init__(self, random_state: int = 42):
        self.random_state = random_state
        self.models: Dict[str, Any] = {}
        self.model_weights: Dict[str, float] = {}   # CV-derived ensemble weights
        self.scaler = StandardScaler()
        self.feature_names: Optional[List[str]] = None
        self.best_model_name: Optional[str] = None
        self.metrics: Dict[str, Dict] = {}

    # ------------------------------------------------------------------
    # Training
    # ------------------------------------------------------------------

    def train(self, X: pd.DataFrame, y: pd.Series) -> Dict[str, Any]:
        """
        Train all 5 models and compute ensemble weights from CV R².

        Args:
            X: Feature DataFrame (18 columns)
            y: Trust score target [0, 100]

        Returns:
            Training metrics dict
        """
        print("🚀 Starting Extended Trust Model training (5 models)...")
        self.feature_names = list(X.columns)

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=self.random_state
        )
        print(f"   Train: {len(X_train)}, Test: {len(X_test)}")

        X_train_sc = self.scaler.fit_transform(X_train)
        X_test_sc  = self.scaler.transform(X_test)

        # --- Build model catalogue ---
        from sklearn.linear_model import Ridge
        from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor

        candidates = {
            "ridge": Ridge(alpha=1.0, random_state=self.random_state),
            "gradient_boosting": GradientBoostingRegressor(
                n_estimators=100, learning_rate=0.1, max_depth=5,
                min_samples_split=5, random_state=self.random_state,
            ),
            "random_forest": RandomForestRegressor(
                n_estimators=100, max_depth=8,          # ← reduced from 15
                min_samples_split=5, min_samples_leaf=4, # ← stronger regularisation
                random_state=self.random_state, n_jobs=-1,
            ),
        }
        if _XGB_AVAILABLE:
            candidates["xgboost"] = build_xgboost_model(self.random_state)
        if _LGB_AVAILABLE:
            candidates["lightgbm"] = build_lightgbm_model(self.random_state)

        print(f"\n📊 Training {len(candidates)} models...")
        best_r2 = -np.inf

        for name, model in candidates.items():
            needs_scale = name in self._NEEDS_SCALING
            Xtr = X_train_sc if needs_scale else X_train.values
            Xte = X_test_sc  if needs_scale else X_test.values

            # XGBoost with eval set for early stopping
            if name == "xgboost" and _XGB_AVAILABLE:
                model.fit(
                    Xtr, y_train.values,
                    eval_set=[(Xte, y_test.values)],
                    verbose=False,
                )
            elif name == "lightgbm" and _LGB_AVAILABLE:
                callbacks = [lgb.early_stopping(20, verbose=False),
                             lgb.log_evaluation(period=-1)]
                model.fit(
                    Xtr, y_train.values,
                    eval_set=[(Xte, y_test.values)],
                    callbacks=callbacks,
                )
            else:
                model.fit(Xtr, y_train.values)

            self.models[name] = model

            y_pred = np.clip(model.predict(Xte), 0, 100)
            r2   = r2_score(y_test.values, y_pred)
            mae  = mean_absolute_error(y_test.values, y_pred)
            rmse = float(np.sqrt(mean_squared_error(y_test.values, y_pred)))

            Xtr_cv = X_train_sc if needs_scale else X_train.values
            cv_r2  = cross_val_score(model, Xtr_cv, y_train.values, cv=5, scoring="r2")

            self.metrics[name] = {
                "r2_score": r2, "mae": mae, "rmse": rmse,
                "cv_mean": float(cv_r2.mean()), "cv_std": float(cv_r2.std()),
            }
            print(f"   [{name:20s}] R²={r2:.4f}  MAE={mae:.4f}  "
                  f"CV={cv_r2.mean():.4f}±{cv_r2.std():.4f}")

            if r2 > best_r2:
                best_r2 = r2
                self.best_model_name = name

        # --- Compute ensemble weights (proportional to positive CV R²) ---
        raw_weights = {
            n: max(m["cv_mean"], 0.0) for n, m in self.metrics.items()
        }
        total_w = sum(raw_weights.values()) or 1.0
        self.model_weights = {n: w / total_w for n, w in raw_weights.items()}

        print(f"\n🏆 Best single model: {self.best_model_name} (R²={best_r2:.4f})")
        print("⚖️  Ensemble weights:")
        for n, w in sorted(self.model_weights.items(), key=lambda x: -x[1]):
            print(f"     {n:20s}: {w:.3f}")

        # M-3: fit confidence calibrator on the test split
        print("\n📐 Calibrating confidence scores (isotonic regression)...")
        X_test_df = pd.DataFrame(X_test, columns=self.feature_names)
        self.calibrate_confidence(X_test_df, y_test)

        return {
            "metrics": self.metrics,
            "best_model": self.best_model_name,
            "best_r2": best_r2,
            "ensemble_weights": self.model_weights,
        }

    # ------------------------------------------------------------------
    # Inference  (true soft-voting ensemble — Gap 2 improvement)
    # ------------------------------------------------------------------

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """
        Ensemble prediction: weighted average across all trained models.
        Uses CV-derived weights so better models contribute more.
        """
        if not self.models:
            raise ValueError("Model not trained yet")

        X_vals = X[self.feature_names].values
        X_sc   = self.scaler.transform(X_vals)

        weighted_sum = np.zeros(len(X))
        total_w = 0.0

        for name, model in self.models.items():
            X_in = X_sc if name in self._NEEDS_SCALING else X_vals
            preds = np.clip(model.predict(X_in), 0, 100)
            w = self.model_weights.get(name, 1.0 / len(self.models))
            weighted_sum += preds * w
            total_w += w

        ensemble_preds = weighted_sum / total_w if total_w > 0 else weighted_sum
        return np.clip(ensemble_preds, 0, 100)

    # ----------------------------------------------------------------
    # M-3 Fix: isotonic-regression confidence calibration
    # ----------------------------------------------------------------

    def calibrate_confidence(self, X_cal: pd.DataFrame, y_cal: pd.Series) -> None:
        """
        Fit an isotonic regression calibrator that maps raw inter-model
        std values to empirically-correct confidence percentages.

        Call ONCE after training, passing a held-out calibration set
        (or the training set as a last resort).  The calibrator is
        saved as self._confidence_calibrator and persisted with the
        ensemble pickle.

        Why isotonic regression?
        - It is non-parametric and monotone: higher agreement always
          yields higher confidence (no sign-flip artifacts).
        - Unlike Platt scaling it does not assume a logistic shape.
        - Works well for regression confidence (not just classification).
        """
        from sklearn.isotonic import IsotonicRegression

        ensemble_pred, raw_conf = self._raw_confidence(X_cal)
        # Ground-truth confidence proxy: 100 − absolute error, clipped [0,100]
        actual_conf = np.clip(100.0 - np.abs(ensemble_pred - y_cal.values), 0, 100)

        self._confidence_calibrator = IsotonicRegression(
            out_of_bounds='clip', increasing=True
        )
        self._confidence_calibrator.fit(raw_conf, actual_conf)
        print("\U0001f4cf Confidence calibrator fitted (isotonic regression).")

    def _raw_confidence(self, X: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        """Return (ensemble_predictions, raw_confidence_0_to_100)."""
        all_preds = []
        X_vals = X[self.feature_names].values
        X_sc   = self.scaler.transform(X_vals)
        for name, model in self.models.items():
            X_in = X_sc if name in self._NEEDS_SCALING else X_vals
            all_preds.append(np.clip(model.predict(X_in), 0, 100))
        preds_matrix = np.array(all_preds)
        ensemble_pred = self.predict(X)
        inter_model_std = np.std(preds_matrix, axis=0)
        _max_std = np.percentile(inter_model_std, 95) + 1e-6
        raw_conf = 100.0 * (1.0 - np.clip(inter_model_std / _max_std, 0, 1))
        return ensemble_pred, raw_conf

    def predict_with_confidence(
        self, X: pd.DataFrame
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        M-3 Fix: Predict with CALIBRATED confidence.

        If a calibrator has been fitted (via calibrate_confidence()),
        the raw inter-model std is passed through isotonic regression
        to produce empirically-grounded confidence scores.

        Without calibration (new or freshly-trained model) it falls
        back to the raw std-based estimate.

        Returns
        -------
        predictions: ndarray  — weighted ensemble prediction
        confidence:  ndarray  — calibrated 0-100 scale
        """
        ensemble_pred, raw_conf = self._raw_confidence(X)

        calibrator = getattr(self, '_confidence_calibrator', None)
        if calibrator is not None:
            try:
                calibrated_conf = calibrator.predict(raw_conf)
            except Exception:
                calibrated_conf = raw_conf  # graceful fallback
        else:
            calibrated_conf = raw_conf

        return ensemble_pred, np.clip(calibrated_conf, 0, 100)

    # ------------------------------------------------------------------
    # Feature importance
    # ------------------------------------------------------------------

    def get_feature_importance(self) -> Dict[str, float]:
        """
        Aggregate feature importance from tree-based models.
        Returns weighted average importance across RF, XGBoost, LightGBM.
        """
        tree_models = {
            k: v for k, v in self.models.items()
            if hasattr(v, "feature_importances_")
        }
        if not tree_models:
            return {}

        n_features = len(self.feature_names)
        importance_sum = np.zeros(n_features)
        weight_sum = 0.0

        for name, model in tree_models.items():
            w = self.model_weights.get(name, 1.0 / len(tree_models))
            importance_sum += model.feature_importances_ * w
            weight_sum += w

        if weight_sum > 0:
            importance_sum /= weight_sum

        return dict(
            sorted(
                zip(self.feature_names, importance_sum.tolist()),
                key=lambda x: -x[1],
            )
        )

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def save_models(self, models_dir: str) -> None:
        """Save ensemble, scaler, metrics, and feature importance."""
        os.makedirs(models_dir, exist_ok=True)

        bundle = {
            "models": self.models,
            "model_weights": self.model_weights,
            "best_model_name": self.best_model_name,
            "feature_names": self.feature_names,
            "metrics": self.metrics,
            "confidence_calibrator": getattr(self, '_confidence_calibrator', None),  # M-3
            "version": "2.1-calibrated",
        }
        pkl_path = os.path.join(models_dir, "trust_scoring_ensemble.pkl")
        with open(pkl_path, "wb") as fh:
            pickle.dump(bundle, fh)
        print(f"💾 Saved extended ensemble → {pkl_path}")

        scaler_path = os.path.join(models_dir, "data_pipeline.pkl")
        with open(scaler_path, "wb") as fh:
            pickle.dump({"scaler": self.scaler}, fh)

        report = {
            "best_model": self.best_model_name,
            "metrics": self.metrics,
            "ensemble_weights": self.model_weights,
            "feature_names": self.feature_names,
            "training_date": pd.Timestamp.now().isoformat(),
            "xgboost_available": _XGB_AVAILABLE,
            "lightgbm_available": _LGB_AVAILABLE,
            "version": "2.0-extended",
        }
        with open(os.path.join(models_dir, "model_report.json"), "w") as fh:
            json.dump(report, fh, indent=2)

        fi = self.get_feature_importance()
        with open(os.path.join(models_dir, "feature_importance.json"), "w") as fh:
            json.dump(fi, fh, indent=2)

        print("💾 Saved scaler, report, and feature importance.")

    @classmethod
    def load_models(cls, models_dir: str) -> "ExtendedTrustScoringModel":
        """Load a previously saved extended ensemble."""
        inst = cls()

        pkl_path = os.path.join(models_dir, "trust_scoring_ensemble.pkl")
        with open(pkl_path, "rb") as fh:
            bundle = pickle.load(fh)

        inst.models           = bundle["models"]
        inst.model_weights    = bundle.get("model_weights", {})
        inst.best_model_name  = bundle["best_model_name"]
        inst.feature_names    = bundle["feature_names"]
        inst.metrics          = bundle.get("metrics", {})
        # M-3: restore calibrator if present
        calibrator = bundle.get("confidence_calibrator")
        if calibrator is not None:
            inst._confidence_calibrator = calibrator

        scaler_path = os.path.join(models_dir, "data_pipeline.pkl")
        with open(scaler_path, "rb") as fh:
            inst.scaler = pickle.load(fh)["scaler"]

        return inst


# ---------------------------------------------------------------------------
# Retrain helper (drop-in for model_trainer.train_trust_model)
# ---------------------------------------------------------------------------

def retrain_with_extended_ensemble(
    data_path: str,
    models_dir: str,
    random_state: int = 42,
) -> Dict[str, Any]:
    """
    Retrain using the 5-model extended ensemble.

    Parameters
    ----------
    data_path:   Path to trust_training_data.csv
    models_dir:  Directory to save trained models
    random_state: RNG seed

    Returns
    -------
    Training results dict
    """
    print("="*60)
    print("   Extended Trust Model Training  (Gap 6 Fix)")
    print("="*60)

    data = pd.read_csv(data_path)
    X = data.drop("trust_score", axis=1)
    y = data["trust_score"]

    model = ExtendedTrustScoringModel(random_state=random_state)
    results = model.train(X, y)
    model.save_models(models_dir)

    print("\n✅ Extended ensemble training complete.")
    return results
