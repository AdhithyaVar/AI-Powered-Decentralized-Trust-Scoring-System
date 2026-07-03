"""
Fraud Detection System
Identifies suspicious users and patterns using anomaly detection
"""

from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.svm import OneClassSVM
import numpy as np
import pandas as pd
from typing import Dict, List, Any, Tuple
import pickle
import os


class FraudDetector:
    """
    Fraud detection using anomaly detection algorithms
    """
    
    def __init__(self):
        """Initialize fraud detector"""
        self.isolation_forest = IsolationForest(
            contamination=0.1,  # 10% expected fraud rate
            random_state=42,
            n_estimators=100
        )
        self.one_class_svm = OneClassSVM(
            kernel='rbf',
            gamma='auto',
            nu=0.1  # 10% outliers expected
        )
        self.scaler = StandardScaler()
        self.is_trained = False
        self.feature_names = None
    
    def train(self, X: pd.DataFrame):
        """
        Train fraud detection models
        
        Args:
            X: Training features
        """
        print("🔍 Training fraud detection models...")
        
        self.feature_names = list(X.columns)
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        # Train Isolation Forest
        self.isolation_forest.fit(X_scaled)
        
        # Train One-Class SVM
        self.one_class_svm.fit(X_scaled)
        
        self.is_trained = True
        print("✅ Fraud detection models trained")
    
    def evaluate_metrics(self, X_test: pd.DataFrame, y_true: np.ndarray) -> Dict[str, float]:
        """
        Compute fraud detection evaluation metrics (Precision, Recall, F1).
        y_true: 1 = fraud, 0 = normal
        """
        from sklearn.metrics import precision_score, recall_score, f1_score, roc_auc_score
        if not self.is_trained:
            return {}
        X_scaled = self.scaler.transform(X_test[self.feature_names])
        if_preds = self.isolation_forest.predict(X_scaled)  # -1=anomaly, 1=normal
        y_pred = (if_preds == -1).astype(int)
        metrics = {
            "precision": round(precision_score(y_true, y_pred, zero_division=0), 4),
            "recall":    round(recall_score(y_true, y_pred, zero_division=0), 4),
            "f1_score":  round(f1_score(y_true, y_pred, zero_division=0), 4),
        }
        # AUC on anomaly scores (more negative = more anomalous = fraud)
        try:
            scores = -self.isolation_forest.score_samples(X_scaled)  # flip sign
            metrics["roc_auc"] = round(roc_auc_score(y_true, scores), 4)
        except Exception:
            metrics["roc_auc"] = None
        print("\U0001f4ca Fraud detector metrics:")
        for k, v in metrics.items():
            print(f"   {k:12s}: {v}")
        return metrics

    def predict_fraud(
        self,
        features: pd.DataFrame
    ) -> Dict[str, Any]:
        """
        Predict fraud probability
        
        Args:
            features: User features
            
        Returns:
            Fraud prediction results
        """
        if not self.is_trained:
            # Fallback to rule-based detection
            return self._rule_based_detection(features)
        
        # Scale features
        X_scaled = self.scaler.transform(features[self.feature_names])
        
        # Isolation Forest prediction
        if_pred = self.isolation_forest.predict(X_scaled)
        if_score = self.isolation_forest.score_samples(X_scaled)
        
        # One-Class SVM prediction
        svm_pred = self.one_class_svm.predict(X_scaled)
        
        # Combine predictions
        is_fraud_if = if_pred[0] == -1
        is_fraud_svm = svm_pred[0] == -1
        
        # Calculate fraud score (0-100)
        # More negative anomaly score = higher fraud risk
        fraud_score = self._calculate_fraud_score(if_score[0])
        
        # Determine risk level
        if fraud_score >= 75:
            risk_level = "Critical"
        elif fraud_score >= 50:
            risk_level = "High"
        elif fraud_score >= 30:
            risk_level = "Medium"
        else:
            risk_level = "Low"
        
        # Identify suspicious patterns
        suspicious_patterns = self._identify_patterns(features)
        
        return {
            'is_fraud': is_fraud_if or is_fraud_svm,
            'fraud_score': fraud_score,
            'risk_level': risk_level,
            'confidence': 0.85 if (is_fraud_if and is_fraud_svm) else 0.65,
            'suspicious_patterns': suspicious_patterns,
            'model_used': 'ensemble'
        }
    
    def _calculate_fraud_score(self, anomaly_score: float) -> float:
        """
        Convert anomaly score to fraud risk score (0-100)
        
        Args:
            anomaly_score: Anomaly score from Isolation Forest (more negative = more anomalous)
            
        Returns:
            Fraud score (0-100)
        """
        # Typical anomaly scores range from -0.5 to 0.5
        # Normalize to 0-100 scale
        # More negative = higher fraud risk
        
        fraud_score = (-anomaly_score + 0.5) * 100
        fraud_score = np.clip(fraud_score, 0, 100)
        
        return float(fraud_score)
    
    def _rule_based_detection(
        self,
        features: pd.DataFrame
    ) -> Dict[str, Any]:
        """
        Fallback rule-based fraud detection
        
        Args:
            features: User features
            
        Returns:
            Fraud prediction
        """
        fraud_indicators = []
        fraud_score = 0
        
        # Check for suspicious patterns
        feature_dict = features.iloc[0].to_dict()
        
        # Very high dispute rate
        if feature_dict.get('dispute_rate', 0) > 0.3:
            fraud_indicators.append("High dispute rate")
            fraud_score += 30
        
        # Very low completion rate
        if feature_dict.get('project_completion_rate', 1) < 0.5:
            fraud_indicators.append("Low project completion")
            fraud_score += 25
        
        # Many payment delays
        if feature_dict.get('payment_delay_rate', 0) > 0.2:
            fraud_indicators.append("Frequent payment delays")
            fraud_score += 20
        
        # Poor quality consistency
        if feature_dict.get('quality_consistency', 1) < 0.4:
            fraud_indicators.append("Inconsistent quality")
            fraud_score += 15
        
        # High revision rate
        if feature_dict.get('revision_rate', 0) > 0.5:
            fraud_indicators.append("Excessive revision requests")
            fraud_score += 10
        
        # Determine risk level
        if fraud_score >= 60:
            risk_level = "High"
            is_fraud = True
        elif fraud_score >= 40:
            risk_level = "Medium"
            is_fraud = False
        else:
            risk_level = "Low"
            is_fraud = False
        
        return {
            'is_fraud': is_fraud,
            'fraud_score': fraud_score,
            'risk_level': risk_level,
            'confidence': 0.70,
            'suspicious_patterns': fraud_indicators,
            'model_used': 'rule_based'
        }
    
    def _identify_patterns(
        self,
        features: pd.DataFrame
    ) -> List[str]:
        """
        Identify specific suspicious patterns
        
        Args:
            features: User features
            
        Returns:
            List of suspicious patterns
        """
        patterns = []
        feature_dict = features.iloc[0].to_dict()
        
        # Pattern detection rules
        if feature_dict.get('dispute_rate', 0) > 0.25:
            patterns.append("Unusually high dispute rate")
        
        if feature_dict.get('project_completion_rate', 1) < 0.6:
            patterns.append("Many incomplete projects")
        
        if feature_dict.get('avg_quality_rating', 5) < 2.5:
            patterns.append("Consistently poor quality ratings")
        
        if feature_dict.get('payment_delay_rate', 0) > 0.15:
            patterns.append("Frequent payment issues")
        
        if feature_dict.get('on_time_delivery_rate', 1) < 0.5:
            patterns.append("Rarely delivers on time")
        
        if feature_dict.get('revision_rate', 0) > 0.4:
            patterns.append("Excessive revision requests")
        
        return patterns
    
    def save_models(self, models_dir: str):
        """Save trained fraud detection models"""
        os.makedirs(models_dir, exist_ok=True)
        
        model_data = {
            'isolation_forest': self.isolation_forest,
            'one_class_svm': self.one_class_svm,
            'scaler': self.scaler,
            'feature_names': self.feature_names,
            'is_trained': self.is_trained
        }
        
        filepath = os.path.join(models_dir, 'fraud_detection_models.pkl')
        with open(filepath, 'wb') as f:
            pickle.dump(model_data, f)
        
        print(f"💾 Saved fraud detection models to: {filepath}")
    
    @classmethod
    def load_models(cls, models_dir: str) -> 'FraudDetector':
        """Load trained fraud detection models"""
        detector = cls()
        
        filepath = os.path.join(models_dir, 'fraud_detection_models.pkl')
        with open(filepath, 'rb') as f:
            model_data = pickle.load(f)
        
        detector.isolation_forest = model_data['isolation_forest']
        detector.one_class_svm = model_data['one_class_svm']
        detector.scaler = model_data['scaler']
        detector.feature_names = model_data['feature_names']
        detector.is_trained = model_data['is_trained']
        
        return detector


if __name__ == "__main__":
    print("="*60)
    print("   Fraud Detection System Test")
    print("="*60 + "\n")
    
    # Generate test data
    print("1️⃣ Generating test data...")
    np.random.seed(42)
    
    # Normal users
    normal_data = pd.DataFrame({
        'on_time_delivery_rate': np.random.beta(5, 2, 100),
        'project_completion_rate': np.random.beta(6, 2, 100),
        'dispute_rate': np.random.beta(1, 10, 100),
        'payment_delay_rate': np.random.beta(1, 15, 100),
        'avg_quality_rating': np.clip(np.random.normal(4.0, 0.5, 100), 1, 5),
        'quality_consistency': np.random.beta(5, 3, 100),
        'revision_rate': np.random.beta(2, 8, 100)
    })
    
    # Fraudulent users
    fraud_data = pd.DataFrame({
        'on_time_delivery_rate': np.random.beta(2, 5, 20),  # Low
        'project_completion_rate': np.random.beta(2, 6, 20),  # Low
        'dispute_rate': np.random.beta(5, 2, 20),  # High
        'payment_delay_rate': np.random.beta(4, 3, 20),  # High
        'avg_quality_rating': np.clip(np.random.normal(2.5, 0.8, 20), 1, 5),  # Low
        'quality_consistency': np.random.beta(2, 6, 20),  # Low
        'revision_rate': np.random.beta(5, 3, 20)  # High
    })
    
    # Combine data
    all_data = pd.concat([normal_data, fraud_data], ignore_index=True)
    
    # Train detector
    print("\n2️⃣ Training fraud detector...")
    detector = FraudDetector()
    detector.train(all_data)
    
    # Test on fraud example
    print("\n3️⃣ Testing on suspicious user...")
    suspicious_user = pd.DataFrame([{
        'on_time_delivery_rate': 0.3,
        'project_completion_rate': 0.4,
        'dispute_rate': 0.4,
        'payment_delay_rate': 0.3,
        'avg_quality_rating': 2.0,
        'quality_consistency': 0.3,
        'revision_rate': 0.6
    }])
    
    result = detector.predict_fraud(suspicious_user)
    print(f"   Fraud Detected: {result['is_fraud']}")
    print(f"   Risk Level: {result['risk_level']}")
    print(f"   Fraud Score: {result['fraud_score']:.1f}/100")
    print(f"   Confidence: {result['confidence']:.1%}")
    print(f"   Suspicious Patterns:")
    for pattern in result['suspicious_patterns']:
        print(f"      - {pattern}")
    
    print("\n✅ Fraud detection test complete!")
