"""
Trust Scoring ML Model Trainer
Trains ensemble of models for trust score prediction
"""

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import r2_score, mean_absolute_error, mean_squared_error
import pickle
import os
from typing import Dict, Tuple
import json

class TrustScoringModel:
    """Ensemble ML model for trust scoring"""
    
    def __init__(self, random_state: int = 42):
        self.random_state = random_state
        self.models = {}
        self.scaler = StandardScaler()
        self.feature_names = None
        self.best_model_name = None
        self.metrics = {}
    
    def train(self, X: pd.DataFrame, y: pd.Series) -> Dict:
        """
        Train multiple models and create ensemble
        
        Args:
            X: Feature DataFrame
            y: Target trust scores
            
        Returns:
            Training metrics dictionary
        """
        print("🚀 Starting model training...")
        
        # Store feature names
        self.feature_names = list(X.columns)
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=self.random_state
        )
        
        print(f"   Train size: {len(X_train)}, Test size: {len(X_test)}")
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Train multiple models
        print("\n📊 Training models...")
        
        # 1. Random Forest
        print("   1️⃣ Random Forest...")
        rf = RandomForestRegressor(
            n_estimators=100,
            max_depth=15,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=self.random_state,
            n_jobs=-1
        )
        rf.fit(X_train, y_train)
        self.models['random_forest'] = rf
        
        # 2. Gradient Boosting
        print("   2️⃣ Gradient Boosting...")
        gb = GradientBoostingRegressor(
            n_estimators=100,
            learning_rate=0.1,
            max_depth=5,
            min_samples_split=5,
            random_state=self.random_state
        )
        gb.fit(X_train_scaled, y_train)
        self.models['gradient_boosting'] = gb
        
        # 3. Ridge Regression
        print("   3️⃣ Ridge Regression...")
        ridge = Ridge(alpha=1.0, random_state=self.random_state)
        ridge.fit(X_train_scaled, y_train)
        self.models['ridge'] = ridge
        
        # Evaluate all models
        print("\n📈 Evaluating models...")
        best_r2 = -np.inf
        
        for name, model in self.models.items():
            # Prepare data based on model
            if name == 'random_forest':
                X_test_eval = X_test
            else:
                X_test_eval = X_test_scaled
            
            # Predictions
            y_pred = model.predict(X_test_eval)
            y_pred = np.clip(y_pred, 0, 100)  # Ensure valid range
            
            # Metrics
            r2 = r2_score(y_test, y_pred)
            mae = mean_absolute_error(y_test, y_pred)
            rmse = np.sqrt(mean_squared_error(y_test, y_pred))
            
            # Cross-validation
            if name == 'random_forest':
                cv_scores = cross_val_score(model, X_train, y_train, cv=5, scoring='r2')
            else:
                cv_scores = cross_val_score(model, X_train_scaled, y_train, cv=5, scoring='r2')
            
            self.metrics[name] = {
                'r2_score': r2,
                'mae': mae,
                'rmse': rmse,
                'cv_mean': cv_scores.mean(),
                'cv_std': cv_scores.std()
            }
            
            print(f"   {name}:")
            print(f"      R² Score: {r2:.4f}")
            print(f"      MAE: {mae:.4f}")
            print(f"      RMSE: {rmse:.4f}")
            print(f"      CV Mean: {cv_scores.mean():.4f} (+/- {cv_scores.std():.4f})")
            
            # Track best model
            if r2 > best_r2:
                best_r2 = r2
                self.best_model_name = name
        
        print(f"\n🏆 Best Model: {self.best_model_name} (R² = {best_r2:.4f})")
        
        # Feature importance (from Random Forest)
        feature_importance = self._get_feature_importance()
        
        return {
            'metrics': self.metrics,
            'best_model': self.best_model_name,
            'best_r2': best_r2,
            'feature_importance': feature_importance
        }
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """
        Predict trust scores using best model
        
        Args:
            X: Feature DataFrame
            
        Returns:
            Predicted trust scores
        """
        if self.best_model_name is None:
            raise ValueError("Model not trained yet")
        
        model = self.models[self.best_model_name]
        
        # Prepare features
        if self.best_model_name == 'random_forest':
            X_scaled = X[self.feature_names]
        else:
            X_scaled = self.scaler.transform(X[self.feature_names])
        
        # Predict
        predictions = model.predict(X_scaled)
        predictions = np.clip(predictions, 0, 100)
        
        return predictions
    
    def predict_with_confidence(self, X: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        """
        Predict with confidence estimates
        
        Returns:
            predictions, confidence_scores
        """
        predictions = self.predict(X)
        
        # Get predictions from all models for ensemble confidence
        all_predictions = []
        for name, model in self.models.items():
            if name == 'random_forest':
                X_scaled = X[self.feature_names]
            else:
                X_scaled = self.scaler.transform(X[self.feature_names])
            
            preds = model.predict(X_scaled)
            all_predictions.append(preds)
        
        all_predictions = np.array(all_predictions)
        
        # Calculate confidence based on agreement
        std_predictions = np.std(all_predictions, axis=0)
        max_std = 20.0  # Maximum expected std
        confidence = 100 * (1 - np.clip(std_predictions / max_std, 0, 1))
        
        return predictions, confidence
    
    def _get_feature_importance(self) -> Dict:
        """Get feature importance from Random Forest"""
        if 'random_forest' not in self.models:
            return {}
        
        rf = self.models['random_forest']
        importance = rf.feature_importances_
        
        feature_importance = {
            name: float(imp) 
            for name, imp in zip(self.feature_names, importance)
        }
        
        # Sort by importance
        feature_importance = dict(
            sorted(feature_importance.items(), key=lambda x: x[1], reverse=True)
        )
        
        return feature_importance
    
    def save_models(self, models_dir: str):
        """Save trained models to disk"""
        os.makedirs(models_dir, exist_ok=True)
        
        # Save ensemble
        ensemble_data = {
            'models': self.models,
            'best_model_name': self.best_model_name,
            'feature_names': self.feature_names,
            'metrics': self.metrics
        }
        
        ensemble_path = os.path.join(models_dir, 'trust_scoring_ensemble.pkl')
        with open(ensemble_path, 'wb') as f:
            pickle.dump(ensemble_data, f)
        print(f"💾 Saved ensemble to: {ensemble_path}")
        
        # Save scaler
        scaler_data = {
            'scaler': self.scaler
        }
        scaler_path = os.path.join(models_dir, 'data_pipeline.pkl')
        with open(scaler_path, 'wb') as f:
            pickle.dump(scaler_data, f)
        print(f"💾 Saved scaler to: {scaler_path}")
        
        # Save feature importance
        feature_importance = self._get_feature_importance()
        importance_path = os.path.join(models_dir, 'feature_importance.json')
        with open(importance_path, 'w') as f:
            json.dump(feature_importance, f, indent=2)
        print(f"💾 Saved feature importance to: {importance_path}")
        
        # Save metrics report
        report_path = os.path.join(models_dir, 'model_report.json')
        report = {
            'best_model': self.best_model_name,
            'metrics': self.metrics,
            'feature_names': self.feature_names,
            'training_date': pd.Timestamp.now().isoformat()
        }
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2)
        print(f"💾 Saved model report to: {report_path}")
    
    @classmethod
    def load_models(cls, models_dir: str) -> 'TrustScoringModel':
        """Load trained models from disk"""
        model_instance = cls()
        
        # Load ensemble
        ensemble_path = os.path.join(models_dir, 'trust_scoring_ensemble.pkl')
        with open(ensemble_path, 'rb') as f:
            ensemble_data = pickle.load(f)
        
        model_instance.models = ensemble_data['models']
        model_instance.best_model_name = ensemble_data['best_model_name']
        model_instance.feature_names = ensemble_data['feature_names']
        model_instance.metrics = ensemble_data.get('metrics', {})
        
        # Load scaler
        scaler_path = os.path.join(models_dir, 'data_pipeline.pkl')
        with open(scaler_path, 'rb') as f:
            scaler_data = pickle.load(f)
        model_instance.scaler = scaler_data['scaler']
        
        return model_instance


def train_trust_model(use_extended: bool = True):
    """
    Main training function.

    [Gap 6 Fix] When use_extended=True (default), delegates to
    ExtendedTrustScoringModel which includes XGBoost and LightGBM
    alongside Ridge, GB, and RF, and uses weighted ensemble prediction
    rather than single-best-model selection.
    """
    print("="*60)
    print("   Trust Scoring Model Training")
    print("="*60 + "\n")
    
    # Load training data
    data_path = os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'trust_training_data.csv')
    
    if not os.path.exists(data_path):
        print("❌ Training data not found!")
        print(f"   Expected at: {data_path}")
        print("   Run data_generator.py first!")
        return
    
    print(f"📂 Loading training data from: {data_path}")
    data = pd.read_csv(data_path)

    X = data.drop('trust_score', axis=1)
    y = data['trust_score']

    print(f"   Loaded {len(data)} samples with {len(X.columns)} features\n")

    models_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'trained_models')

    # [Gap 6 Fix] Use ExtendedTrustScoringModel by default
    if use_extended:
        from .extended_ensemble import retrain_with_extended_ensemble
        data_path_abs = os.path.join(
            os.path.dirname(__file__), '..', '..', 'data', 'trust_training_data.csv'
        )
        results = retrain_with_extended_ensemble(data_path_abs, models_dir)
        return results

    # Original 3-model path (kept for reference)
    model = TrustScoringModel()
    results = model.train(X, y)
    model.save_models(models_dir)
    
    # Test on scenarios
    print("\n🧪 Testing on predefined scenarios...")
    scenarios_path = os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'test_scenarios.csv')
    
    if os.path.exists(scenarios_path):
        scenarios = pd.read_csv(scenarios_path)
        X_test = scenarios.drop('expected_score', axis=1)
        y_expected = scenarios['expected_score']
        
        predictions, confidence = model.predict_with_confidence(X_test)
        
        print("\n   Scenario Results:")
        print("   " + "-"*50)
        for i in range(len(scenarios)):
            print(f"   Scenario {i+1}: Expected={y_expected.iloc[i]:.1f}, "
                  f"Predicted={predictions[i]:.1f}, Confidence={confidence[i]:.1f}%")
    
    print("\n" + "="*60)
    print("✅ MODEL TRAINING COMPLETE!")
    print("="*60)
    print(f"\n🏆 Best Model: {results['best_model']}")
    print(f"📊 R² Score: {results['best_r2']:.4f}")
    print(f"\n💾 Models saved to: {models_dir}")
    print("\n🚀 Ready to integrate with backend!")


if __name__ == "__main__":
    train_trust_model()
