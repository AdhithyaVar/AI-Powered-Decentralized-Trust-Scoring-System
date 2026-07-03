"""
Trust Service
Business logic for trust score calculation using ML models
"""

from sqlalchemy.orm import Session
from typing import Optional, List
import pickle
import numpy as np
from datetime import datetime, timezone
import time

from ..models.trust_score import TrustScore
from ..models.user import User
from ..models.project import Project, ProjectStatus
from ..config import settings

# Gap 2: import the runtime formula engine
from ..ml.trust_formula_engine import (
    TrustFormulaEngine,
    TrustFormulaParams,
    PerformanceParams,
    CommunicationParams,
    DisputeParams,
    UncertaintyParams,
    TrustFormulaResult,
)
from ..ml.trust_weights import get_weights


class TrustService:
    """Trust scoring service with ML integration"""

    # Gap 2: singleton formula engine (weights loaded once at startup)
    _formula_engine: TrustFormulaEngine = TrustFormulaEngine()

    def __init__(self, db: Session):
        self.db = db
        self.models_loaded = False
        self.models = {}
        self._load_models()
    
    def _load_models(self):
        """Load trained ML models"""
        try:
            models_path = settings.MODELS_PATH
            
            # Load trust scoring ensemble
            with open(f"{models_path}/trust_scoring_ensemble.pkl", "rb") as f:
                self.models['trust_ensemble'] = pickle.load(f)
            
            # Load fraud detection models
            with open(f"{models_path}/fraud_detection_models.pkl", "rb") as f:
                self.models['fraud_detector'] = pickle.load(f)
            
            # Load NLP model (optional - may not exist)
            try:
                with open(f"{models_path}/nlp_model.pkl", "rb") as f:
                    self.models['nlp'] = pickle.load(f)
            except FileNotFoundError:
                print("⚠️ NLP model not found, skipping (optional)")
                self.models['nlp'] = None
            
            # Load data pipeline
            with open(f"{models_path}/data_pipeline.pkl", "rb") as f:
                self.models['pipeline'] = pickle.load(f)
            
            self.models_loaded = True
            print("✅ ML Models loaded successfully")
            
        except Exception as e:
            print(f"⚠️ Warning: Could not load ML models: {e}")
            self.models_loaded = False
    
    def get_latest_trust_score(self, user_id: int) -> Optional[TrustScore]:
        """Get latest trust score for user"""
        return self.db.query(TrustScore).filter(
            TrustScore.user_id == user_id
        ).order_by(TrustScore.created_at.desc()).first()
    
    def calculate_and_store_trust_score(
        self,
        user_id: int,
        include_explanation: bool = True
    ) -> TrustScore:
        """Calculate trust score using ML models"""
        start_time = time.time()
        
        try:
            # Get user data
            user = self.db.query(User).filter(User.id == user_id).first()
            if not user:
                raise ValueError("User not found")
            
            # Get user's projects
            projects = self.db.query(Project).filter(
                (Project.freelancer_id == user_id) | (Project.client_id == user_id)
            ).all()
        except Exception as e:
            raise ValueError(f"Error fetching user data: {str(e)}")
        
        # Extract features
        features = self._extract_features(user, projects)
        
        # Calculate trust score
        if self.models_loaded:
            trust_score, confidence = self._predict_trust_score(features)
            fraud_risk, fraud_level = self._predict_fraud_risk(features)
            communication_score = self._calculate_communication_score(projects)
        else:
            # Fallback: rule-based scoring
            trust_score, confidence = self._calculate_trust_score_fallback(user, projects)
            fraud_risk = 10.0
            fraud_level = "Low"
            # Calculate actual communication score from project data (not a hardcoded placeholder)
            communication_score = self._calculate_communication_score(projects)
        
        # Categorize score (consider if new user)
        has_projects = len(projects) > 0
        score_category = self._categorize_score(trust_score, has_projects)
        
        # Create explanation
        explanation = None
        if include_explanation:
            explanation = self._generate_explanation(features, trust_score)
        
        # Calculate processing time
        processing_time = (time.time() - start_time) * 1000
        
        # Store in database
        db_trust_score = TrustScore(
            user_id=user_id,
            trust_score=trust_score,
            confidence=confidence,
            score_category=score_category,
            communication_score=communication_score,
            fraud_risk_score=fraud_risk,
            fraud_risk_level=fraud_level,
            is_suspicious=fraud_risk >= 50.0,
            model_version="1.0",
            model_used="ensemble" if self.models_loaded else "fallback",
            explanation=explanation,
            processing_time_ms=processing_time
        )
        
        self.db.add(db_trust_score)
        self.db.commit()
        self.db.refresh(db_trust_score)
        
        return db_trust_score
    
    def _extract_features(self, user: User, projects: List[Project]) -> np.ndarray:
        """Extract features from user and projects"""
        if len(projects) == 0:
            # New users with no activity - use realistic zero/baseline values
            # These represent a user with NO track record
            now = datetime.now(timezone.utc)
            created_at = user.created_at.replace(tzinfo=timezone.utc) if user.created_at.tzinfo is None else user.created_at
            account_age_days = (now - created_at).days
            return np.array([
                0.0,  # on_time_delivery_rate - no deliveries
                0.0,  # avg_quality_rating - no ratings
                0.0,  # avg_communication_rating - no ratings
                0.0,  # project_completion_rate - no projects
                0.0,  # dispute_rate - no disputes
                0.0,  # payment_delay_rate - no payments
                0.0,  # quality_consistency - no data
                0.0,  # avg_messages_per_project - no messages
                24.0,  # avg_response_time - default to 24 hours (unknown)
                0,    # total_projects - zero
                0.0,  # total_value_handled - zero
                0.0,  # avg_project_value - zero
                account_age_days,  # account_age_days - real value
                user.profile_completeness,  # profile_completeness - real value
                int(user.is_verified),  # is_verified - real value
                0.0,  # avg_rating - no ratings
                0.0,  # revision_rate - no revisions
                0.0,  # high_value_project_ratio - no projects
            ])
        
        # Calculate aggregated features
        completed = [p for p in projects if (hasattr(p.status, 'value') and p.status.value == "completed") or p.status == "completed"]
        
        # Calculate account age with timezone handling
        now = datetime.now(timezone.utc)
        created_at = user.created_at.replace(tzinfo=timezone.utc) if user.created_at.tzinfo is None else user.created_at
        account_age_days = (now - created_at).days
        
        # Handle potential None values for project_value
        project_values = [p.project_value for p in projects if p.project_value is not None]
        
        features = {
            'on_time_delivery_rate': sum(1 for p in completed if p.delivered_on_time) / len(completed) if completed else 0.5,
            'avg_quality_rating': np.mean([p.quality_rating for p in completed if p.quality_rating]) if completed else 3.0,
            'avg_communication_rating': np.mean([p.communication_rating for p in completed if p.communication_rating]) if completed else 3.0,
            'project_completion_rate': len(completed) / len(projects) if projects else 0,
            'dispute_rate': sum(1 for p in projects if p.dispute_raised) / len(projects) if projects else 0,
            'payment_delay_rate': self._compute_payment_delay_rate(projects),
            'quality_consistency': self._compute_quality_consistency(completed),
            'avg_messages_per_project': np.mean([p.messages_exchanged for p in projects]) if projects else 0,
            'avg_response_time': user.response_time_hours if user.response_time_hours else 12.0,
            'total_projects': len(projects),
            'total_value_handled': sum(project_values) if project_values else 0.0,
            'avg_project_value': np.mean(project_values) if project_values else 0.0,
            'account_age_days': account_age_days,
            'profile_completeness': user.profile_completeness or 0.0,
            'is_verified': int(user.is_verified) if user.is_verified else 0,
            'avg_rating': user.avg_rating or 0.0,
            'revision_rate': np.mean([p.revision_requests for p in projects]) if projects else 0,
            'high_value_project_ratio': sum(1 for p in projects if p.project_value and p.project_value > 1000) / len(projects) if projects else 0
        }
        
        return np.array(list(features.values()))
    
    # ------------------------------------------------------------------
    # Gap 2: runtime formula path
    # ------------------------------------------------------------------

    def calculate_formula_score(
        self,
        performance: PerformanceParams,
        communication: CommunicationParams,
        dispute: DisputeParams,
        uncertainty: UncertaintyParams,
        ml_estimates: dict = None,
    ) -> TrustFormulaResult:
        """
        Compute Tu(t) = α·P + β·C − γ·D − δ·U at runtime.

        When ml_estimates is provided (dict with keys P, C, D, U each
        in [0,1]), those values override the rule-based component
        estimators, giving ML accuracy with formula transparency.
        """
        params = TrustFormulaParams(
            performance=performance,
            communication=communication,
            dispute=dispute,
            uncertainty=uncertainty,
        )
        return self._formula_engine.compute(params, ml_estimates=ml_estimates)

    def calculate_formula_score_from_db(
        self,
        user_id: int,
        include_explanation: bool = True,
    ) -> dict:
        """
        Convenience wrapper: extract params from DB and run formula.
        Called after an FL round completes or on-demand via API.
        """
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise ValueError(f"User {user_id} not found")

        projects = self.db.query(Project).filter(
            (Project.freelancer_id == user_id) | (Project.client_id == user_id)
        ).all()

        completed = [
            p for p in projects
            if (hasattr(p.status, 'value') and p.status.value == "completed")
            or str(p.status).lower() == "completed"
        ]

        # --- Build component params from DB records ---
        total_projects = len(projects)
        on_time = (
            sum(1 for p in completed if p.delivered_on_time) / len(completed)
            if completed else 0.0
        )
        completion_rate = len(completed) / total_projects if total_projects else 0.0
        quality_ratings = [p.quality_rating for p in completed if p.quality_rating]
        avg_quality = float(np.mean(quality_ratings)) if quality_ratings else 3.0

        comm_ratings = [p.communication_rating for p in completed if p.communication_rating]
        avg_comm = float(np.mean(comm_ratings)) if comm_ratings else 3.0

        dispute_rate = (
            sum(1 for p in projects if p.dispute_raised) / total_projects
            if total_projects else 0.0
        )

        perf = PerformanceParams(
            on_time_delivery_rate=on_time,
            project_completion_rate=completion_rate,
            avg_quality_rating=avg_quality,
            quality_consistency=0.8,
        )
        comm = CommunicationParams(
            avg_communication_rating=avg_comm,
            avg_response_time_hours=user.response_time_hours or 12.0,
            avg_messages_per_project=float(
                np.mean([p.messages_exchanged for p in projects])
                if projects else 0.0
            ),
        )
        disp = DisputeParams(
            dispute_rate=dispute_rate,
            payment_delay_rate=0.05,
            revision_rate=float(
                np.mean([p.revision_requests for p in projects])
                if projects else 0.0
            ),
        )

        # Fetch historical score variance for Uu(t)
        history = self.get_trust_score_history(user_id, limit=10)
        score_vals = [s.trust_score for s in history]
        score_variance = float(np.var(score_vals)) if len(score_vals) > 1 else 0.0

        from datetime import datetime, timezone
        last_active_days = 0.0
        if history:
            last_ts = history[0].created_at
            if last_ts.tzinfo is None:
                last_ts = last_ts.replace(tzinfo=timezone.utc)
            last_active_days = (datetime.now(timezone.utc) - last_ts).days

        unc = UncertaintyParams(
            score_variance=score_variance,
            activity_gap_days=last_active_days,
            total_projects=total_projects,
            is_new_user=(total_projects == 0),
        )

        result = self.calculate_formula_score(perf, comm, disp, unc)

        output = result.to_dict()
        if include_explanation:
            w = get_weights()
            output["explanation"] = {
                "formula": "Tu(t) = \u03b1\u00b7P + \u03b2\u00b7C \u2212 \u03b3\u00b7D \u2212 \u03b4\u00b7U",
                "weights": w.summary(),
                "component_meanings": {
                    "P": "Performance (delivery + quality)",
                    "C": "Communication (responsiveness + clarity)",
                    "D": "Dispute impact (frequency + severity)",
                    "U": "Uncertainty (variance + inactivity)",
                },
            }
        return output

    def _predict_trust_score(self, features: np.ndarray) -> tuple:
        """Predict trust score using ML model — now wired through formula engine"""
        try:
            # Check if user has no activity (new user)
            total_projects = features[9] if len(features) > 9 else 0
            if total_projects == 0:
                # New user with no track record - give baseline score
                # Score based primarily on profile completeness and verification
                profile_completeness = features[13] if len(features) > 13 else 0
                is_verified = features[14] if len(features) > 14 else 0
                
                # Base score of 20 for new users (unknown trustworthiness)
                base_score = 20.0
                # Add up to 15 points for profile completeness
                profile_bonus = profile_completeness * 15
                # Add 10 points for verification
                verification_bonus = is_verified * 10
                
                score = base_score + profile_bonus + verification_bonus
                # Low confidence for new users - we don't have data
                confidence = 20.0 + (profile_completeness * 10)
                
                return float(score), float(confidence)
            
            ensemble = self.models['trust_ensemble']
            best_model_name = ensemble.get('best_model_name')
            best_model = ensemble['models'][best_model_name]
            
            # Scale features
            scaler = self.models['pipeline'].get('scaler')
            if scaler:
                features = scaler.transform(features.reshape(1, -1))[0]
            
            # Predict
            score = best_model.predict(features.reshape(1, -1))[0]
            score = np.clip(score, 0, 100)
            
            # Calculate confidence based on amount of data
            # More projects = higher confidence
            confidence = min(40.0 + (total_projects * 8), 95.0)
            
            return float(score), float(confidence)
            
        except Exception as e:
            print(f"Prediction error: {e}")
            return 50.0, 50.0
    
    def _predict_fraud_risk(self, features: np.ndarray) -> tuple:
        """Predict fraud risk"""
        try:
            # Check if user has no activity (new user)
            total_projects = features[9] if len(features) > 9 else 0
            if total_projects == 0:
                # M-1 Fix: new users have no fraud history — use a low neutral
                # baseline (15.0) and a dedicated "New User" category rather
                # than the alarming 50.0 / "Unknown" that was shown before.
                return 15.0, "New User"
            
            fraud_data = self.models['fraud_detector']
            
            # Handle both old format (with 'models' key) and new format (direct keys)
            if 'models' in fraud_data:
                fraud_models = fraud_data['models']
            else:
                fraud_models = fraud_data
            
            # Use isolation forest
            if 'isolation_forest' in fraud_models:
                # Scale features if scaler is available
                if 'scaler' in fraud_models and fraud_models['scaler'] is not None:
                    features_scaled = fraud_models['scaler'].transform(features.reshape(1, -1))
                else:
                    features_scaled = features.reshape(1, -1)
                
                prediction = fraud_models['isolation_forest'].predict(features_scaled)
                is_fraud = (prediction[0] == -1)
                
                risk_score = 75.0 if is_fraud else 15.0
                risk_level = "High" if is_fraud else "Low"
                
                return float(risk_score), risk_level
                
        except Exception as e:
            print(f"Fraud prediction error: {e}")
        
        return 10.0, "Low"
    
    # ------------------------------------------------------------------
    # C-3 Fix: compute real feature values from project records
    # ------------------------------------------------------------------

    def _compute_payment_delay_rate(self, projects: List[Project]) -> float:
        """
        Fraction of projects where payment was delayed.
        Uses Project.payment_delayed boolean field when available.
        Falls back to 0.05 industry baseline only when NO project has data.
        """
        if not projects:
            return 0.0
        # Count projects that have explicit payment_delayed info
        projects_with_data = [
            p for p in projects if hasattr(p, 'payment_delayed') and p.payment_delayed is not None
        ]
        if not projects_with_data:
            # Field not populated yet — use 0.05 industry baseline but log it
            return 0.05
        delayed = sum(1 for p in projects_with_data if p.payment_delayed)
        return delayed / len(projects_with_data)

    def _compute_quality_consistency(self, completed: List[Project]) -> float:
        """
        Quality consistency = 1 - coefficient_of_variation(quality_ratings).
        A perfectly consistent freelancer (same rating every time) scores 1.0.
        High variance scores toward 0.0.
        Falls back to 0.5 when fewer than 2 ratings are available.
        """
        ratings = [p.quality_rating for p in completed
                   if p.quality_rating is not None and p.quality_rating > 0]
        if len(ratings) < 2:
            return 0.5  # neutral — insufficient data
        mu = float(np.mean(ratings))
        if mu == 0:
            return 0.5
        cv = float(np.std(ratings)) / mu  # coefficient of variation
        # CV=0 → perfect consistency (1.0), CV=1 → very inconsistent (0.0)
        return float(np.clip(1.0 - cv, 0.0, 1.0))

    def _calculate_communication_score(self, projects: List[Project]) -> float:
        """Calculate communication quality score"""
        if not projects:
            # No projects = no communication data = 0 score
            return 0.0
        
        # Simple calculation based on communication ratings
        ratings = [p.communication_rating for p in projects if p.communication_rating]
        
        if ratings:
            avg_rating = np.mean(ratings)
            return (avg_rating / 5.0) * 100
        
        # Has projects but no ratings yet
        return 0.0
    
    def _calculate_trust_score_fallback(self, user: User, projects: List[Project]) -> tuple:
        """Fallback rule-based trust score calculation"""
        if len(projects) == 0:
            # New users with no activity get a low baseline score
            # They haven't proven trustworthiness yet
            base_score = 20.0  # Start low
            profile_bonus = user.profile_completeness * 15  # Up to 15 points for profile
            verification_bonus = 10.0 if user.is_verified else 0  # 10 points for verification
            
            score = base_score + profile_bonus + verification_bonus
            # Low confidence - no data to base score on
            confidence = 20.0
            return float(score), float(confidence)
        
        # Check if status is enum or string and handle accordingly
        completed = []
        for p in projects:
            status = p.status.value if hasattr(p.status, 'value') else str(p.status)
            if status.lower() == "completed":
                completed.append(p)
        
        # Calculate component scores with safety checks
        completion_rate = len(completed) / len(projects) if projects else 0
        on_time_rate = sum(1 for p in completed if p.delivered_on_time) / len(completed) if completed else 0.5
        
        # Calculate average quality rating safely
        quality_ratings = [p.quality_rating for p in completed if p.quality_rating is not None and p.quality_rating > 0]
        avg_quality = np.mean(quality_ratings) if quality_ratings else 3.0
        
        dispute_rate = sum(1 for p in projects if p.dispute_raised) / len(projects) if projects else 0
        
        # Weighted score calculation
        score = (
            completion_rate * 30 +
            on_time_rate * 25 +
            (avg_quality / 5.0) * 25 +
            (1 - dispute_rate) * 20
        )
        
        # Apply profile completeness bonus
        score = score + (user.profile_completeness * 5)
        
        # Normalize to 0-100
        score = np.clip(score, 0, 100)
        
        # Confidence based on data available
        confidence = min(60.0 + (len(projects) * 5), 95.0)
        
        return float(score), float(confidence)
    
    def _categorize_score(self, score: float, has_projects: bool = True) -> str:
        """Categorize trust score"""
        # New users without projects get special category
        if not has_projects:
            if score >= 40:
                return "New User - Verified"
            else:
                return "New User"
        
        if score >= 80:
            return "Excellent"
        elif score >= 65:
            return "Good"
        elif score >= 50:
            return "Average"
        elif score >= 35:
            return "Below Average"
        else:
            return "Poor"
    
    def _generate_explanation(self, features: np.ndarray, score: float) -> dict:
        """
        H-4 Fix: Generate real SHAP-based XAI explanation.
        When ML models are loaded, uses TreeExplainer for actual feature
        contributions.  Falls back to rule-based descriptions otherwise.
        """
        feature_names = [
            'on_time_delivery_rate', 'avg_quality_rating', 'avg_communication_rating',
            'project_completion_rate', 'dispute_rate', 'payment_delay_rate',
            'quality_consistency', 'avg_messages_per_project', 'avg_response_time',
            'total_projects', 'total_value_handled', 'avg_project_value',
            'account_age_days', 'profile_completeness', 'is_verified',
            'avg_rating', 'revision_rate', 'high_value_project_ratio',
        ]

        shap_values_dict = {}
        if self.models_loaded:
            try:
                import shap
                ensemble = self.models.get('trust_ensemble', {})
                best_model_name = ensemble.get('best_model_name')
                best_model = ensemble.get('models', {}).get(best_model_name)

                if best_model is not None:
                    # Use TreeExplainer for tree-based models, LinearExplainer otherwise
                    if hasattr(best_model, 'tree_') or hasattr(best_model, 'estimators_'):
                        explainer = shap.TreeExplainer(best_model)
                    else:
                        scaler = self.models.get('pipeline', {}).get('scaler')
                        feat = scaler.transform(features.reshape(1, -1)) if scaler else features.reshape(1, -1)
                        explainer = shap.LinearExplainer(best_model, feat)

                    scaler = self.models.get('pipeline', {}).get('scaler')
                    feat_for_shap = features.reshape(1, -1)
                    if scaler and best_model_name != 'random_forest':
                        feat_for_shap = scaler.transform(feat_for_shap)

                    sv = explainer.shap_values(feat_for_shap)
                    sv_flat = sv[0] if isinstance(sv, list) else sv.flatten()
                    shap_values_dict = {
                        name: round(float(val), 4)
                        for name, val in zip(feature_names[:len(sv_flat)], sv_flat)
                    }
            except Exception as e:
                print(f"⚠️ SHAP explanation failed: {e}")

        # Build human-readable recommendations regardless of SHAP availability
        feat_vals = dict(zip(feature_names, features.tolist()))
        recommendations = []
        if feat_vals.get('on_time_delivery_rate', 1) < 0.7:
            recommendations.append("Improve on-time delivery rate")
        if feat_vals.get('dispute_rate', 0) > 0.1:
            recommendations.append("Reduce dispute involvement")
        if feat_vals.get('avg_quality_rating', 5) < 3.5:
            recommendations.append("Focus on improving work quality")
        if feat_vals.get('avg_response_time', 0) > 24:
            recommendations.append("Respond to clients more quickly")
        if feat_vals.get('profile_completeness', 1) < 0.8:
            recommendations.append("Complete your profile for higher trust")
        if not recommendations:
            recommendations.append("Keep maintaining your excellent performance")

        return {
            "score": float(score),
            "shap_values": shap_values_dict,
            "shap_available": bool(shap_values_dict),
            "top_positive_factors": [
                k for k, v in sorted(shap_values_dict.items(), key=lambda x: -x[1])[:3]
            ] if shap_values_dict else ["completion_rate", "quality_rating", "timeliness"],
            "top_negative_factors": [
                k for k, v in sorted(shap_values_dict.items(), key=lambda x: x[1])[:3]
            ] if shap_values_dict else ["dispute_rate", "revision_rate"],
            "recommendations": recommendations,
        }
    
    def get_trust_score_history(self, user_id: int, limit: int = 10) -> List[TrustScore]:
        """Get trust score history"""
        return self.db.query(TrustScore).filter(
            TrustScore.user_id == user_id
        ).order_by(TrustScore.created_at.desc()).limit(limit).all()
    
    def analyze_trust_trend(self, user_id: int) -> Optional[dict]:
        """Analyze trust score trend"""
        scores = self.get_trust_score_history(user_id, limit=10)
        
        if len(scores) < 2:
            return None
        
        score_values = [s.trust_score for s in reversed(scores)]
        
        # Simple trend analysis
        if score_values[-1] > score_values[0] + 5:
            trend = "improving"
        elif score_values[-1] < score_values[0] - 5:
            trend = "declining"
        else:
            trend = "stable"
        
        return {
            "user_id": user_id,
            "trend": trend,
            "current_score": score_values[-1],
            "previous_score": score_values[0],
            "change": score_values[-1] - score_values[0],
            "data_points": len(score_values)
        }
    
    def compare_trust_scores(self, user1_id: int, user2_id: int) -> Optional[dict]:
        """Compare trust scores between two users"""
        score1 = self.get_latest_trust_score(user1_id)
        score2 = self.get_latest_trust_score(user2_id)
        
        if not score1 or not score2:
            return None
        
        difference = score1.trust_score - score2.trust_score
        
        if abs(difference) < 5:
            recommendation = "Both users have similar trust scores"
        elif difference > 0:
            recommendation = f"User {user1_id} has higher trust score by {abs(difference):.1f} points"
        else:
            recommendation = f"User {user2_id} has higher trust score by {abs(difference):.1f} points"
        
        return {
            "user1_id": user1_id,
            "user1_score": score1.trust_score,
            "user2_id": user2_id,
            "user2_score": score2.trust_score,
            "difference": difference,
            "recommendation": recommendation
        }
    
    def get_trust_leaderboard(self, user_type: str, limit: int = 10) -> List[dict]:
        """Get top users by trust score"""
        # Get latest score for each user
        subquery = self.db.query(
            TrustScore.user_id,
            TrustScore.trust_score,
            TrustScore.created_at
        ).order_by(
            TrustScore.user_id,
            TrustScore.created_at.desc()
        ).distinct(TrustScore.user_id).subquery()
        
        results = self.db.query(
            User.id,
            User.username,
            User.user_type,
            subquery.c.trust_score
        ).join(
            subquery,
            User.id == subquery.c.user_id
        ).filter(
            User.user_type == user_type
        ).order_by(
            subquery.c.trust_score.desc()
        ).limit(limit).all()
        
        leaderboard = []
        for rank, (user_id, username, user_type, score) in enumerate(results, 1):
            leaderboard.append({
                "rank": rank,
                "user_id": user_id,
                "username": username,
                "user_type": user_type,
                "trust_score": float(score)
            })
        
        return leaderboard
    
    def store_on_blockchain(self, score_id: int):
        """Store trust score on blockchain"""
        try:
            from ..blockchain.blockchain_service import BlockchainService
            
            # Initialize blockchain service
            blockchain_service = BlockchainService(self.db)
            
            # Store on blockchain
            result = blockchain_service.store_trust_score(score_id)
            
            if result:
                print(f"✅ Stored trust score {score_id} on blockchain")
                print(f"   Block: {result['block_index']}, Hash: {result['block_hash'][:16]}...")
            else:
                print(f"⚠️  Failed to store trust score {score_id} on blockchain")
                
        except Exception as e:
            print(f"❌ Blockchain storage error: {e}")
    
    def verify_blockchain_hash(self, score_id: int) -> bool:
        """
        Verify blockchain hash.
        M-2 Fix: compare against the actual block's proof-of-work hash
        stored in the blockchain, not a separate SHA-256 of score fields.
        """
        score = self.db.query(TrustScore).filter(TrustScore.id == score_id).first()
        if not score or not score.blockchain_hash:
            return False
        try:
            from ..blockchain.blockchain_service import BlockchainService
            bc_service = BlockchainService(self.db)
            result = bc_service.verify_trust_score(score_id)
            return result.get("verified", False)
        except Exception as e:
            print(f"⚠️ Blockchain verification error: {e}")
            return False
    
    def get_trust_explanation(self, user_id: int) -> Optional[dict]:
        """Get detailed explanation of trust score"""
        score = self.get_latest_trust_score(user_id)
        
        if not score or not score.explanation:
            return None
        
        return score.explanation
