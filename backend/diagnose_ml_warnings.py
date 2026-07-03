"""
ML Version Compatibility Diagnostic Tool
Identifies and fixes version incompatibility warnings in the ML system
"""

import sys
import warnings
import importlib
import pickle
from pathlib import Path

# Capture all warnings
warnings.filterwarnings('default')

def check_package_versions():
    """Check installed package versions"""
    print("="*60)
    print("   PACKAGE VERSION CHECK")
    print("="*60 + "\n")
    
    packages = {
        'numpy': 'numpy',
        'scikit-learn': 'sklearn',
        'pandas': 'pandas',
        'scipy': 'scipy',
        'xgboost': 'xgboost',
        'lightgbm': 'lightgbm',
        'nltk': 'nltk',
        'shap': 'shap',
        'lime': 'lime'
    }
    
    results = {}
    for name, import_name in packages.items():
        try:
            module = importlib.import_module(import_name)
            version = getattr(module, '__version__', 'unknown')
            results[name] = {
                'installed': True,
                'version': version
            }
            print(f"✅ {name:20s} {version}")
        except ImportError as e:
            results[name] = {
                'installed': False,
                'error': str(e)
            }
            print(f"❌ {name:20s} NOT INSTALLED - {e}")
    
    return results

def check_model_compatibility():
    """Check if trained models are compatible with current versions"""
    print("\n" + "="*60)
    print("   MODEL COMPATIBILITY CHECK")
    print("="*60 + "\n")
    
    models_path = Path("./trained_models")
    
    if not models_path.exists():
        print("❌ Models directory not found!")
        return
    
    model_files = [
        "trust_scoring_ensemble.pkl",
        "fraud_detection_models.pkl",
        "data_pipeline.pkl",
        "nlp_model.pkl"
    ]
    
    issues = []
    
    for model_file in model_files:
        model_path = models_path / model_file
        
        if not model_path.exists():
            print(f"⚠️  {model_file}: NOT FOUND")
            continue
        
        print(f"\n📦 Loading {model_file}...")
        
        try:
            with warnings.catch_warnings(record=True) as w:
                warnings.simplefilter("always")
                
                with open(model_path, 'rb') as f:
                    model_data = pickle.load(f)
                
                if w:
                    print(f"   ⚠️  {len(w)} warnings detected:")
                    for warning in w:
                        print(f"      - {warning.category.__name__}: {warning.message}")
                        issues.append({
                            'file': model_file,
                            'category': warning.category.__name__,
                            'message': str(warning.message)
                        })
                else:
                    print(f"   ✅ No warnings")
                
                # Check model structure
                if isinstance(model_data, dict):
                    print(f"   📊 Structure: Dictionary with {len(model_data)} keys")
                    if 'models' in model_data:
                        print(f"      Models: {list(model_data['models'].keys())}")
                else:
                    print(f"   📊 Structure: {type(model_data).__name__}")
        
        except Exception as e:
            print(f"   ❌ ERROR loading model: {e}")
            issues.append({
                'file': model_file,
                'category': 'LoadError',
                'message': str(e)
            })
    
    return issues

def test_ml_components():
    """Test individual ML components for warnings"""
    print("\n" + "="*60)
    print("   ML COMPONENT TESTING")
    print("="*60 + "\n")
    
    test_results = {}
    
    # Test Data Generator
    print("1️⃣  Testing Data Generator...")
    try:
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            
            from app.ml.data_generator import TrustDataGenerator
            generator = TrustDataGenerator()
            data = generator.generate(n_samples=5)
            
            test_results['data_generator'] = {
                'status': 'success',
                'warnings': len(w),
                'warning_messages': [str(warning.message) for warning in w]
            }
            
            if w:
                print(f"   ⚠️  {len(w)} warnings")
                for warning in w:
                    print(f"      - {warning.message}")
            else:
                print(f"   ✅ No warnings")
    except Exception as e:
        test_results['data_generator'] = {
            'status': 'error',
            'error': str(e)
        }
        print(f"   ❌ Error: {e}")
    
    # Test Fraud Detector
    print("\n2️⃣  Testing Fraud Detector...")
    try:
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            
            from app.ml.fraud_detector import FraudDetector
            detector = FraudDetector()
            
            test_features = {
                'on_time_delivery_rate': 0.95,
                'dispute_rate': 0.05,
                'avg_quality_rating': 4.5,
                'project_completion_rate': 0.90
            }
            result = detector.detect_fraud(test_features)
            
            test_results['fraud_detector'] = {
                'status': 'success',
                'warnings': len(w),
                'warning_messages': [str(warning.message) for warning in w]
            }
            
            if w:
                print(f"   ⚠️  {len(w)} warnings")
                for warning in w:
                    print(f"      - {warning.message}")
            else:
                print(f"   ✅ No warnings")
    except Exception as e:
        test_results['fraud_detector'] = {
            'status': 'error',
            'error': str(e)
        }
        print(f"   ❌ Error: {e}")
    
    # Test NLP Analyzer
    print("\n3️⃣  Testing NLP Analyzer...")
    try:
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            
            from app.ml.nlp_analyzer import NLPAnalyzer
            analyzer = NLPAnalyzer()
            result = analyzer.analyze_communication("This is a test message")
            
            test_results['nlp_analyzer'] = {
                'status': 'success',
                'warnings': len(w),
                'warning_messages': [str(warning.message) for warning in w]
            }
            
            if w:
                print(f"   ⚠️  {len(w)} warnings")
                for warning in w:
                    print(f"      - {warning.message}")
            else:
                print(f"   ✅ No warnings")
    except Exception as e:
        test_results['nlp_analyzer'] = {
            'status': 'error',
            'error': str(e)
        }
        print(f"   ❌ Error: {e}")
    
    return test_results

def generate_fix_recommendations(issues, test_results):
    """Generate recommendations to fix identified issues"""
    print("\n" + "="*60)
    print("   FIX RECOMMENDATIONS")
    print("="*60 + "\n")
    
    if not issues and all(r.get('warnings', 0) == 0 for r in test_results.values()):
        print("✅ No issues found! ML system is working correctly.")
        return
    
    print("🔧 Issues detected. Here are the recommended fixes:\n")
    
    # Common sklearn warnings
    sklearn_warnings = [i for i in issues if 'sklearn' in str(i['message']).lower()]
    if sklearn_warnings:
        print("1️⃣  Scikit-learn Version Warnings:")
        print("   These warnings occur when models were trained with a different sklearn version")
        print("   ")
        print("   FIX: Retrain models with current sklearn version")
        print("   RUN: python retrain_models_quick.py")
        print()
    
    # Numpy warnings
    numpy_warnings = [i for i in issues if 'numpy' in str(i['message']).lower()]
    if numpy_warnings:
        print("2️⃣  NumPy Version Warnings:")
        print("   Numpy array handling may have changed between versions")
        print("   ")
        print("   FIX: Ensure numpy==2.0.2 is installed")
        print("   RUN: pip install numpy==2.0.2")
        print()
    
    # Deprecation warnings
    deprecation_warnings = [i for i in issues if 'deprecat' in str(i['message']).lower()]
    if deprecation_warnings:
        print("3️⃣  Deprecation Warnings:")
        for w in deprecation_warnings[:3]:
            print(f"   - {w['message']}")
        print("   ")
        print("   FIX: Update code to use newer API versions")
        print()
    
    # Component-specific issues
    for component, result in test_results.items():
        if result.get('status') == 'error':
            print(f"4️⃣  {component.replace('_', ' ').title()} Error:")
            print(f"   {result['error']}")
            print()

def main():
    """Run complete diagnostic"""
    print("\n" + "="*60)
    print("   ML SYSTEM DIAGNOSTIC TOOL")
    print("="*60 + "\n")
    
    # Step 1: Check package versions
    versions = check_package_versions()
    
    # Step 2: Check model compatibility
    issues = check_model_compatibility()
    
    # Step 3: Test ML components
    test_results = test_ml_components()
    
    # Step 4: Generate recommendations
    generate_fix_recommendations(issues, test_results)
    
    # Summary
    print("\n" + "="*60)
    print("   DIAGNOSTIC SUMMARY")
    print("="*60)
    
    total_issues = len(issues) if issues else 0
    total_warnings = sum(r.get('warnings', 0) for r in test_results.values())
    
    print(f"\n📊 Total Issues Found: {total_issues}")
    print(f"⚠️  Total Warnings: {total_warnings}")
    
    if total_issues == 0 and total_warnings == 0:
        print("\n✅ ML SYSTEM STATUS: HEALTHY")
        print("   All components working correctly!")
    else:
        print("\n⚠️  ML SYSTEM STATUS: NEEDS ATTENTION")
        print("   Follow recommendations above to fix issues")
    
    print("\n" + "="*60)

if __name__ == "__main__":
    main()
