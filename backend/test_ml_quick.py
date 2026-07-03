"""
Quick ML System Test
Tests all ML components and generates a health report
"""

import sys
import warnings
from pathlib import Path

# Suppress warnings for clean output
warnings.filterwarnings('ignore')

def print_header(text):
    """Print formatted header"""
    print("\n" + "="*60)
    print(f"   {text}")
    print("="*60)

def print_status(component, status, details=""):
    """Print component status"""
    icon = "✅" if status else "❌"
    print(f"{icon} {component:30s} {details}")

def test_imports():
    """Test that all required packages can be imported"""
    print_header("TESTING PACKAGE IMPORTS")
    
    packages = {
        'numpy': 'numpy',
        'pandas': 'pandas',
        'scikit-learn': 'sklearn',
        'scipy': 'scipy',
        'nltk': 'nltk',
        'vaderSentiment': 'vaderSentiment',
    }
    
    all_good = True
    for name, import_name in packages.items():
        try:
            module = __import__(import_name)
            version = getattr(module, '__version__', 'unknown')
            print_status(name, True, f"v{version}")
        except ImportError as e:
            print_status(name, False, str(e))
            all_good = False
    
    return all_good

def test_model_files():
    """Test that model files exist and are loadable"""
    print_header("TESTING MODEL FILES")
    
    models_path = Path("./trained_models")
    
    if not models_path.exists():
        print_status("Models Directory", False, "Directory not found")
        return False
    
    model_files = [
        "trust_scoring_ensemble.pkl",
        "fraud_detection_models.pkl",
        "data_pipeline.pkl",
        "model_metadata.json",
        "model_report.json",
        "feature_importance.json"
    ]
    
    all_good = True
    for filename in model_files:
        file_path = models_path / filename
        exists = file_path.exists()
        
        if exists:
            size = file_path.stat().st_size / 1024  # KB
            print_status(filename, True, f"{size:.1f} KB")
        else:
            print_status(filename, False, "Missing")
            all_good = False
    
    return all_good

def test_model_loading():
    """Test loading models"""
    print_header("TESTING MODEL LOADING")
    
    import pickle
    from pathlib import Path
    
    models_path = Path("./trained_models")
    all_good = True
    warning_count = 0
    
    # Test trust scoring model
    try:
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            
            with open(models_path / "trust_scoring_ensemble.pkl", 'rb') as f:
                model = pickle.load(f)
            
            warning_count += len(w)
            status = len(w) == 0
            details = f"Loaded, {len(w)} warnings" if w else "Loaded successfully"
            print_status("Trust Scoring Model", status, details)
            
            if not status:
                all_good = False
    except Exception as e:
        print_status("Trust Scoring Model", False, f"Error: {e}")
        all_good = False
    
    # Test fraud detection model
    try:
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            
            with open(models_path / "fraud_detection_models.pkl", 'rb') as f:
                model = pickle.load(f)
            
            warning_count += len(w)
            status = len(w) == 0
            details = f"Loaded, {len(w)} warnings" if w else "Loaded successfully"
            print_status("Fraud Detection Model", status, details)
            
            if not status:
                all_good = False
    except Exception as e:
        print_status("Fraud Detection Model", False, f"Error: {e}")
        all_good = False
    
    # Test data pipeline
    try:
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            
            with open(models_path / "data_pipeline.pkl", 'rb') as f:
                pipeline = pickle.load(f)
            
            warning_count += len(w)
            status = len(w) == 0
            details = f"Loaded, {len(w)} warnings" if w else "Loaded successfully"
            print_status("Data Pipeline", status, details)
            
            if not status:
                all_good = False
    except Exception as e:
        print_status("Data Pipeline", False, f"Error: {e}")
        all_good = False
    
    return all_good, warning_count

def test_ml_components():
    """Test ML components"""
    print_header("TESTING ML COMPONENTS")
    
    # Add app to path
    sys.path.insert(0, str(Path.cwd() / "app"))
    
    all_good = True
    
    # Test Data Generator
    try:
        from ml.data_generator import TrustDataGenerator
        generator = TrustDataGenerator()
        data = generator.generate(n_samples=5)
        print_status("Data Generator", True, f"Generated {len(data)} samples")
    except Exception as e:
        print_status("Data Generator", False, str(e))
        all_good = False
    
    # Test Fraud Detector
    try:
        from ml.fraud_detector import FraudDetector
        detector = FraudDetector()
        result = detector.detect_fraud({
            'on_time_delivery_rate': 0.95,
            'dispute_rate': 0.05,
            'avg_quality_rating': 4.5,
            'project_completion_rate': 0.90
        })
        fraud_score = result.get('fraud_score', 0)
        print_status("Fraud Detector", True, f"Fraud score: {fraud_score:.1f}")
    except Exception as e:
        print_status("Fraud Detector", False, str(e))
        all_good = False
    
    # Test NLP Analyzer
    try:
        from ml.nlp_analyzer import NLPAnalyzer
        analyzer = NLPAnalyzer()
        result = analyzer.analyze_communication("Great work! The project looks excellent.")
        sentiment = result.get('sentiment', 'unknown')
        print_status("NLP Analyzer", True, f"Sentiment: {sentiment}")
    except Exception as e:
        print_status("NLP Analyzer", False, str(e))
        all_good = False
    
    return all_good

def test_predictions():
    """Test model predictions"""
    print_header("TESTING MODEL PREDICTIONS")
    
    import pickle
    import pandas as pd
    from pathlib import Path
    
    models_path = Path("./trained_models")
    
    try:
        # Load models
        with open(models_path / "trust_scoring_ensemble.pkl", 'rb') as f:
            ensemble = pickle.load(f)
        
        with open(models_path / "data_pipeline.pkl", 'rb') as f:
            pipeline = pickle.load(f)
        
        # Create test data
        test_data = pd.DataFrame({
            'on_time_delivery_rate': [0.95],
            'project_completion_rate': [0.90],
            'avg_quality_rating': [4.5],
            'quality_consistency': [0.85],
            'avg_communication_rating': [4.8],
            'avg_response_time': [2.5],
            'avg_messages_per_project': [25.0],
            'dispute_rate': [0.05],
            'payment_delay_rate': [0.02],
            'revision_rate': [0.10],
            'total_projects': [50],
            'total_value_handled': [50000],
            'avg_project_value': [1000],
            'account_age_days': [365],
            'profile_completeness': [95],
            'is_verified': [1],
            'avg_rating': [4.6],
            'high_value_project_ratio': [0.30]
        })
        
        # Get best model
        best_model = ensemble['models'][ensemble['best_model_name']]
        
        # Scale data if needed
        if ensemble['best_model_name'] != 'random_forest':
            test_data_scaled = pipeline['scaler'].transform(test_data)
            prediction = best_model.predict(test_data_scaled)[0]
        else:
            prediction = best_model.predict(test_data)[0]
        
        # Clip to valid range
        prediction = max(0, min(100, prediction))
        
        print_status("Trust Score Prediction", True, f"Score: {prediction:.1f}/100")
        return True
        
    except Exception as e:
        print_status("Trust Score Prediction", False, str(e))
        return False

def generate_health_report():
    """Generate overall health report"""
    print_header("ML SYSTEM HEALTH REPORT")
    
    # Run all tests
    imports_ok = test_imports()
    files_ok = test_model_files()
    loading_ok, warning_count = test_model_loading()
    components_ok = test_ml_components()
    predictions_ok = test_predictions()
    
    # Calculate overall health
    total_tests = 5
    passed_tests = sum([imports_ok, files_ok, loading_ok, components_ok, predictions_ok])
    health_percentage = (passed_tests / total_tests) * 100
    
    print_header("SUMMARY")
    
    print(f"\nTests Passed: {passed_tests}/{total_tests}")
    print(f"Health Score: {health_percentage:.0f}%")
    print(f"Warnings: {warning_count}")
    
    if health_percentage == 100 and warning_count == 0:
        status = "EXCELLENT"
        icon = "🟢"
        message = "ML system is fully operational!"
    elif health_percentage >= 80:
        status = "GOOD"
        icon = "🟡"
        message = "ML system is working with minor issues"
    else:
        status = "NEEDS ATTENTION"
        icon = "🔴"
        message = "ML system requires fixes"
    
    print(f"\n{icon} Status: {status}")
    print(f"   {message}")
    
    if warning_count > 0:
        print(f"\n⚠️  {warning_count} version warnings detected")
        print("   Run: python fix_ml_warnings.py")
    
    if health_percentage < 100:
        print("\n📝 Recommended Actions:")
        if not imports_ok:
            print("   1. Install missing packages: pip install -r requirements.txt")
        if not files_ok:
            print("   2. Train models: python retrain_models_quick.py")
        if not loading_ok:
            print("   3. Fix version warnings: python fix_ml_warnings.py")
        if not components_ok:
            print("   4. Check ML component imports")
        if not predictions_ok:
            print("   5. Verify model predictions")
    
    print("\n" + "="*60)
    
    return health_percentage, warning_count

def main():
    """Main execution"""
    print("\n" + "="*60)
    print("   ML SYSTEM QUICK TEST")
    print("="*60)
    print("\nRunning comprehensive ML system tests...\n")
    
    try:
        health, warnings = generate_health_report()
        
        # Exit code based on health
        if health == 100 and warnings == 0:
            sys.exit(0)
        elif health >= 80:
            sys.exit(1)  # Warning state
        else:
            sys.exit(2)  # Error state
            
    except Exception as e:
        print(f"\n❌ Fatal Error: {e}")
        sys.exit(2)

if __name__ == "__main__":
    main()
