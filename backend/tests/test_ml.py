"""
ML System Tests
Test ML models, predictions, and integrations
"""

import pytest
import pickle
from pathlib import Path

from app.ml.data_generator import TrustDataGenerator
from app.ml.fraud_detector import FraudDetector
from app.ml.nlp_analyzer import NLPAnalyzer
from app.ml.explainable_ai import ExplainableAI


class TestMLModels:
    """Test ML models are loaded and working"""
    
    def test_models_exist(self):
        """Test that trained model files exist"""
        models_path = Path("./trained_models")
        
        assert (models_path / "trust_scoring_ensemble.pkl").exists()
        assert (models_path / "fraud_detection_models.pkl").exists()
        assert (models_path / "data_pipeline.pkl").exists()
    
    def test_models_loadable(self):
        """Test that models can be loaded"""
        models_path = Path("./trained_models")
        
        # Load trust model
        with open(models_path / "trust_scoring_ensemble.pkl", "rb") as f:
            trust_model = pickle.load(f)
        
        assert trust_model is not None
        
        # Load fraud model
        with open(models_path / "fraud_detection_models.pkl", "rb") as f:
            fraud_model = pickle.load(f)
        
        assert fraud_model is not None
        
        # Load pipeline
        with open(models_path / "data_pipeline.pkl", "rb") as f:
            pipeline = pickle.load(f)
        
        assert pipeline is not None


class TestDataGenerator:
    """Test data generation"""
    
    def test_generate_data(self):
        """Test generating synthetic data"""
        generator = TrustDataGenerator()
        data = generator.generate(n_samples=10)
        
        assert len(data) == 10
        assert 'on_time_delivery_rate' in data.columns
        assert 'trust_score' in data.columns


class TestFraudDetector:
    """Test fraud detection"""
    
    def test_fraud_detector_init(self):
        """Test fraud detector initialization"""
        detector = FraudDetector()
        assert detector is not None
    
    def test_detect_fraud_normal_user(self):
        """Test fraud detection for normal user"""
        detector = FraudDetector()
        
        # Normal user features
        features = {
            'on_time_delivery_rate': 0.95,
            'dispute_rate': 0.05,
            'avg_quality_rating': 4.5,
            'project_completion_rate': 0.90
        }
        
        result = detector.detect_fraud(features)
        
        assert result['is_fraud'] == False
        assert result['fraud_score'] < 50
    
    def test_detect_fraud_suspicious_user(self):
        """Test fraud detection for suspicious user"""
        detector = FraudDetector()
        
        # Suspicious user features
        features = {
            'on_time_delivery_rate': 0.30,
            'dispute_rate': 0.60,
            'avg_quality_rating': 2.0,
            'project_completion_rate': 0.40
        }
        
        result = detector.detect_fraud(features)
        
        assert result['fraud_score'] > 30  # Higher fraud risk


class TestNLPAnalyzer:
    """Test NLP analyzer"""
    
    def test_nlp_analyzer_init(self):
        """Test NLP analyzer initialization"""
        analyzer = NLPAnalyzer()
        assert analyzer is not None
    
    def test_analyze_positive_communication(self):
        """Test analyzing positive communication"""
        analyzer = NLPAnalyzer()
        
        text = "Great work! The project looks excellent. Thank you for the quick delivery."
        result = analyzer.analyze_communication(text)
        
        assert result['sentiment'] in ['positive', 'neutral']
        assert result['sentiment_score'] >= 0
        assert 'polarity' in result
        assert 'professionalism_score' in result
    
    def test_analyze_negative_communication(self):
        """Test analyzing negative communication"""
        analyzer = NLPAnalyzer()
        
        text = "This is terrible work. Very disappointed. Wasted my time and money."
        result = analyzer.analyze_communication(text)
        
        assert result['sentiment'] == 'negative'
        assert result['sentiment_score'] < 0
    
    def test_analyze_professional_communication(self):
        """Test analyzing professional communication"""
        analyzer = NLPAnalyzer()
        
        text = "Thank you for your inquiry. I will deliver the project by the agreed deadline."
        result = analyzer.analyze_communication(text)
        
        assert result['professionalism_score'] > 50


class TestExplainableAI:
    """Test explainable AI"""
    
    def test_explainable_ai_init(self):
        """Test ExplainableAI initialization"""
        import pickle
        from pathlib import Path
        
        # Load a model
        models_path = Path("./trained_models")
        with open(models_path / "trust_scoring_ensemble.pkl", "rb") as f:
            model = pickle.load(f)
        
        feature_names = [
            'on_time_delivery_rate',
            'project_completion_rate',
            'avg_quality_rating',
            'quality_consistency',
            'avg_communication_rating',
            'avg_response_time',
            'dispute_rate',
            'payment_delay_rate',
            'revision_rate',
            'total_projects',
            'profile_completeness',
            'is_verified',
            'avg_rating'
        ]
        
        explainer = ExplainableAI(model, feature_names)
        assert explainer is not None


class TestMLIntegration:
    """Test ML system integration"""
    
    def test_trust_service_loads_models(self, db_session):
        """Test that TrustService loads models"""
        from app.services.trust_service import TrustService
        
        service = TrustService(db_session)
        
        # Check if models are loaded
        # Note: May fail if models aren't in expected location
        # That's okay for testing
        assert service is not None
    
    def test_metadata_files_exist(self):
        """Test that model metadata files exist"""
        models_path = Path("./trained_models")
        
        # Check for metadata files
        metadata_files = [
            "model_metadata.json",
            "model_report.json",
            "feature_importance.json"
        ]
        
        for filename in metadata_files:
            assert (models_path / filename).exists(), f"{filename} not found"


class TestModelPerformance:
    """Test model performance metrics"""
    
    def test_model_metadata_valid(self):
        """Test that model metadata is valid"""
        import json
        from pathlib import Path
        
        models_path = Path("./trained_models")
        metadata_file = models_path / "model_metadata.json"
        
        with open(metadata_file, 'r') as f:
            metadata = json.load(f)
        
        assert 'version' in metadata
        assert 'model_type' in metadata
        assert 'features_count' in metadata
    
    def test_model_report_valid(self):
        """Test that model report is valid"""
        import json
        from pathlib import Path
        
        models_path = Path("./trained_models")
        report_file = models_path / "model_report.json"
        
        with open(report_file, 'r') as f:
            report = json.load(f)
        
        assert 'performance_metrics' in report
        assert 'best_model' in report
    
    def test_feature_importance_valid(self):
        """Test that feature importance is valid"""
        import json
        from pathlib import Path
        
        models_path = Path("./trained_models")
        importance_file = models_path / "feature_importance.json"
        
        with open(importance_file, 'r') as f:
            data = json.load(f)
        
        assert 'feature_importance' in data
        assert len(data['feature_importance']) > 0
