"""
Automated ML Version Compatibility Fixer
Fixes version incompatibility warnings by retraining models with current package versions
"""

import sys
import os
import warnings
import pickle
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor, IsolationForest
from sklearn.svm import OneClassSVM
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score, mean_absolute_error, mean_squared_error

# Suppress warnings during retraining
warnings.filterwarnings('ignore')

def backup_existing_models():
    """Backup existing models before retraining"""
    print("="*60)
    print("   BACKING UP EXISTING MODELS")
    print("="*60 + "\n")
    
    models_path = Path("./trained_models")
    backup_path = Path("./trained_models_backup")
    
    if not models_path.exists():
        print("⚠️  No existing models to backup")
        return
    
    backup_path.mkdir(exist_ok=True)
    
    import shutil
    for file in models_path.glob("*.pkl"):
        backup_file = backup_path / file.name
        shutil.copy2(file, backup_file)
        print(f"💾 Backed up: {file.name}")
    
    for file in models_path.glob("*.json"):
        backup_file = backup_path / file.name
        shutil.copy2(file, backup_file)
        print(f"💾 Backed up: {file.name}")
    
    print(f"\n✅ Backup complete: {backup_path}")

def load_or_generate_training_data():
    """Load training data or generate if not exists"""
    print("\n" + "="*60)
    print("   LOADING TRAINING DATA")
    print("="*60 + "\n")
    
    data_path = Path("./data/trust_training_data.csv")
    
    if data_path.exists():
        print(f"📂 Loading existing data: {data_path}")
        data = pd.read_csv(data_path)
        print(f"   ✅ Loaded {len(data)} samples")
        return data
    
    print("⚠️  Training data not found. Generating...")
    
    # Import data generator
    sys.path.append(str(Path.cwd() / "app"))
    from ml.data_generator import TrustDataGenerator
    
    generator = TrustDataGenerator()
    data = generator.generate(n_samples=3000)
    
    # Save data
    data_path.parent.mkdir(exist_ok=True)
    data.to_csv(data_path, index=False)
    print(f"   ✅ Generated and saved {len(data)} samples")
    
    return data

def retrain_trust_scoring_model(data):
    """Retrain trust scoring model with current scikit-learn version"""
    print("\n" + "="*60)
    print("   RETRAINING TRUST SCORING MODEL")
    print("="*60 + "\n")
    
    # Prepare data
    X = data.drop('trust_score', axis=1)
    y = data['trust_score']
    
    feature_names = list(X.columns)
    print(f"📊 Features: {len(feature_names)}")
    print(f"📊 Samples: {len(data)}")
    
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    
    # Scale features
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    print("\n🤖 Training models...")
    
    models = {}
    metrics = {}
    
    # 1. Random Forest
    print("   1️⃣  Random Forest...")
    rf = RandomForestRegressor(
        n_estimators=100,
        max_depth=15,
        min_samples_split=5,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1
    )
    rf.fit(X_train, y_train)
    models['random_forest'] = rf
    
    y_pred_rf = rf.predict(X_test)
    y_pred_rf = np.clip(y_pred_rf, 0, 100)
    metrics['random_forest'] = {
        'r2_score': r2_score(y_test, y_pred_rf),
        'mae': mean_absolute_error(y_test, y_pred_rf),
        'rmse': np.sqrt(mean_squared_error(y_test, y_pred_rf))
    }
    print(f"      R² = {metrics['random_forest']['r2_score']:.4f}")
    
    # 2. Gradient Boosting
    print("   2️⃣  Gradient Boosting...")
    gb = GradientBoostingRegressor(
        n_estimators=100,
        learning_rate=0.1,
        max_depth=5,
        min_samples_split=5,
        random_state=42
    )
    gb.fit(X_train_scaled, y_train)
    models['gradient_boosting'] = gb
    
    y_pred_gb = gb.predict(X_test_scaled)
    y_pred_gb = np.clip(y_pred_gb, 0, 100)
    metrics['gradient_boosting'] = {
        'r2_score': r2_score(y_test, y_pred_gb),
        'mae': mean_absolute_error(y_test, y_pred_gb),
        'rmse': np.sqrt(mean_squared_error(y_test, y_pred_gb))
    }
    print(f"      R² = {metrics['gradient_boosting']['r2_score']:.4f}")
    
    # 3. Ridge Regression
    print("   3️⃣  Ridge Regression...")
    ridge = Ridge(alpha=1.0, random_state=42)
    ridge.fit(X_train_scaled, y_train)
    models['ridge'] = ridge
    
    y_pred_ridge = ridge.predict(X_test_scaled)
    y_pred_ridge = np.clip(y_pred_ridge, 0, 100)
    metrics['ridge'] = {
        'r2_score': r2_score(y_test, y_pred_ridge),
        'mae': mean_absolute_error(y_test, y_pred_ridge),
        'rmse': np.sqrt(mean_squared_error(y_test, y_pred_ridge))
    }
    print(f"      R² = {metrics['ridge']['r2_score']:.4f}")
    
    # Find best model
    best_model_name = max(metrics.items(), key=lambda x: x[1]['r2_score'])[0]
    best_r2 = metrics[best_model_name]['r2_score']
    
    print(f"\n🏆 Best Model: {best_model_name} (R² = {best_r2:.4f})")
    
    # Feature importance
    feature_importance = {
        name: float(imp) 
        for name, imp in zip(feature_names, rf.feature_importances_)
    }
    feature_importance = dict(sorted(feature_importance.items(), key=lambda x: x[1], reverse=True))
    
    # Save models
    models_path = Path("./trained_models")
    models_path.mkdir(exist_ok=True)
    
    # Save ensemble
    ensemble_data = {
        'models': models,
        'best_model_name': best_model_name,
        'feature_names': feature_names,
        'metrics': metrics
    }
    
    with open(models_path / "trust_scoring_ensemble.pkl", 'wb') as f:
        pickle.dump(ensemble_data, f, protocol=pickle.HIGHEST_PROTOCOL)
    print(f"\n💾 Saved trust scoring ensemble")
    
    # Save scaler
    scaler_data = {'scaler': scaler}
    with open(models_path / "data_pipeline.pkl", 'wb') as f:
        pickle.dump(scaler_data, f, protocol=pickle.HIGHEST_PROTOCOL)
    print(f"💾 Saved data pipeline")
    
    # Save feature importance
    with open(models_path / "feature_importance.json", 'w') as f:
        json.dump(feature_importance, f, indent=2)
    print(f"💾 Saved feature importance")
    
    # Save model report
    report = {
        'best_model': best_model_name,
        'metrics': metrics,
        'feature_names': feature_names,
        'training_date': pd.Timestamp.now().isoformat(),
        'sklearn_version': __import__('sklearn').__version__,
        'numpy_version': np.__version__,
        'pandas_version': pd.__version__
    }
    
    with open(models_path / "model_report.json", 'w') as f:
        json.dump(report, f, indent=2)
    print(f"💾 Saved model report")
    
    return {
        'best_model': best_model_name,
        'best_r2': best_r2,
        'metrics': metrics
    }

def retrain_fraud_detection_model(data):
    """Retrain fraud detection model"""
    print("\n" + "="*60)
    print("   RETRAINING FRAUD DETECTION MODEL")
    print("="*60 + "\n")
    
    # Prepare features
    fraud_features = [
        'on_time_delivery_rate', 'project_completion_rate',
        'dispute_rate', 'payment_delay_rate', 'revision_rate',
        'avg_quality_rating', 'quality_consistency'
    ]
    
    X = data[fraud_features]
    
    print(f"📊 Training on {len(X)} samples...")
    
    # Train Isolation Forest
    print("   1️⃣  Isolation Forest...")
    iso_forest = IsolationForest(
        contamination=0.1,
        random_state=42,
        n_jobs=-1
    )
    iso_forest.fit(X)
    print("      ✅ Trained")
    
    # Train One-Class SVM
    print("   2️⃣  One-Class SVM...")
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    svm = OneClassSVM(
        nu=0.1,
        kernel='rbf',
        gamma='auto'
    )
    svm.fit(X_scaled)
    print("      ✅ Trained")
    
    # Save models
    models_path = Path("./trained_models")
    
    fraud_models = {
        'isolation_forest': iso_forest,
        'one_class_svm': svm,
        'scaler': scaler,
        'feature_names': fraud_features
    }
    
    with open(models_path / "fraud_detection_models.pkl", 'wb') as f:
        pickle.dump(fraud_models, f, protocol=pickle.HIGHEST_PROTOCOL)
    print(f"\n💾 Saved fraud detection models")
    
    return {'status': 'success'}

def update_metadata():
    """Update model metadata with current versions"""
    print("\n" + "="*60)
    print("   UPDATING METADATA")
    print("="*60 + "\n")
    
    import sklearn
    
    metadata = {
        "training_date": pd.Timestamp.now().isoformat(),
        "models": {
            "trust_scoring": {
                "algorithm": "Ensemble (RF + GBM + Ridge)",
                "status": "retrained"
            },
            "fraud_detection": {
                "algorithm": "IsolationForest + OneClassSVM",
                "status": "retrained"
            },
            "nlp_sentiment": {
                "algorithm": "VADER",
                "status": "ready"
            }
        },
        "versions": {
            "sklearn": sklearn.__version__,
            "numpy": np.__version__,
            "pandas": pd.__version__
        },
        "phase": "II",
        "version": "2.1",
        "status": "production_ready",
        "compatibility": "fixed"
    }
    
    models_path = Path("./trained_models")
    with open(models_path / "model_metadata.json", 'w') as f:
        json.dump(metadata, f, indent=2)
    
    print("💾 Updated model_metadata.json")
    print(f"   sklearn: {sklearn.__version__}")
    print(f"   numpy: {np.__version__}")
    print(f"   pandas: {pd.__version__}")

def verify_fixed_models():
    """Verify that fixed models load without warnings"""
    print("\n" + "="*60)
    print("   VERIFYING FIXED MODELS")
    print("="*60 + "\n")
    
    models_path = Path("./trained_models")
    
    all_good = True
    
    # Test trust scoring model
    print("1️⃣  Testing trust scoring model...")
    try:
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            
            with open(models_path / "trust_scoring_ensemble.pkl", 'rb') as f:
                model = pickle.load(f)
            
            if w:
                print(f"   ⚠️  {len(w)} warnings still present")
                for warning in w:
                    print(f"      - {warning.message}")
                all_good = False
            else:
                print(f"   ✅ No warnings!")
    except Exception as e:
        print(f"   ❌ Error: {e}")
        all_good = False
    
    # Test fraud detection model
    print("\n2️⃣  Testing fraud detection model...")
    try:
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            
            with open(models_path / "fraud_detection_models.pkl", 'rb') as f:
                model = pickle.load(f)
            
            if w:
                print(f"   ⚠️  {len(w)} warnings still present")
                for warning in w:
                    print(f"      - {warning.message}")
                all_good = False
            else:
                print(f"   ✅ No warnings!")
    except Exception as e:
        print(f"   ❌ Error: {e}")
        all_good = False
    
    # Test data pipeline
    print("\n3️⃣  Testing data pipeline...")
    try:
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            
            with open(models_path / "data_pipeline.pkl", 'rb') as f:
                pipeline = pickle.load(f)
            
            if w:
                print(f"   ⚠️  {len(w)} warnings still present")
                all_good = False
            else:
                print(f"   ✅ No warnings!")
    except Exception as e:
        print(f"   ❌ Error: {e}")
        all_good = False
    
    return all_good

def main():
    """Main execution"""
    print("\n" + "="*60)
    print("   ML VERSION COMPATIBILITY FIXER")
    print("="*60 + "\n")
    
    print("This script will:")
    print("  1. Backup existing models")
    print("  2. Retrain all ML models with current package versions")
    print("  3. Verify models load without warnings")
    print("\nThis may take 2-5 minutes...\n")
    
    try:
        # Step 1: Backup
        backup_existing_models()
        
        # Step 2: Load/generate data
        data = load_or_generate_training_data()
        
        # Step 3: Retrain trust scoring
        trust_results = retrain_trust_scoring_model(data)
        
        # Step 4: Retrain fraud detection
        fraud_results = retrain_fraud_detection_model(data)
        
        # Step 5: Update metadata
        update_metadata()
        
        # Step 6: Verify
        all_good = verify_fixed_models()
        
        # Summary
        print("\n" + "="*60)
        print("   FIX COMPLETE")
        print("="*60)
        
        if all_good:
            print("\n✅ ALL MODELS RETRAINED SUCCESSFULLY!")
            print("   No version compatibility warnings detected")
            print(f"\n🏆 Best Trust Model: {trust_results['best_model']}")
            print(f"📊 R² Score: {trust_results['best_r2']:.4f}")
            print("\n🚀 ML system is now fully compatible!")
        else:
            print("\n⚠️  Some warnings may still exist")
            print("   Review output above for details")
        
        print("\n💾 Backup of old models: ./trained_models_backup")
        print("="*60)
        
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        print("\nTrying to restore from backup...")
        
        import shutil
        backup_path = Path("./trained_models_backup")
        models_path = Path("./trained_models")
        
        if backup_path.exists():
            for file in backup_path.glob("*"):
                shutil.copy2(file, models_path / file.name)
            print("✅ Restored from backup")
        
        raise

if __name__ == "__main__":
    main()
