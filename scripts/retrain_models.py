"""
Retrain ML Models with Current Library Versions
This script retrains all ML models to ensure compatibility
"""

import sys
import os
import warnings
warnings.filterwarnings('ignore')

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.ml.model_trainer import TrustScoringModelTrainer
from app.ml.fraud_detector import FraudDetectionModel
from app.ml.data_generator import generate_training_data, generate_fraud_training_data
import pandas as pd

def main():
    print("=" * 60)
    print("  RETRAINING ML MODELS WITH CURRENT VERSIONS")
    print("=" * 60)
    print()
    
    # Check library versions
    import numpy as np
    import sklearn
    print(f"📦 NumPy version: {np.__version__}")
    print(f"📦 Scikit-learn version: {sklearn.__version__}")
    print()
    
    # Generate training data
    print("📊 Generating training data...")
    trust_data = generate_training_data(n_samples=2000)
    fraud_data = generate_fraud_training_data(n_samples=1500)
    print(f"✅ Generated {len(trust_data)} trust score samples")
    print(f"✅ Generated {len(fraud_data)} fraud detection samples")
    print()
    
    # Train trust scoring models
    print("🤖 Training trust scoring models...")
    trust_trainer = TrustScoringModelTrainer()
    
    # Save training data
    os.makedirs('data', exist_ok=True)
    trust_data.to_csv('data/trust_training_data.csv', index=False)
    print("✅ Training data saved to data/trust_training_data.csv")
    
    # Train and save models
    trained_models_dir = '../trained_models'
    os.makedirs(trained_models_dir, exist_ok=True)
    
    results = trust_trainer.train_and_evaluate(trust_data)
    print(f"✅ Trust scoring models trained")
    print(f"   Best model: {results['best_model_name']}")
    print(f"   R² Score: {results['best_score']:.4f}")
    print()
    
    # Train fraud detection
    print("🛡️ Training fraud detection models...")
    fraud_trainer = FraudDetectionModel()
    
    # Prepare fraud data
    X_fraud = fraud_data.drop(['is_fraud'], axis=1)
    y_fraud = fraud_data['is_fraud']
    
    fraud_trainer.train(X_fraud, y_fraud)
    fraud_trainer.save_model(os.path.join(trained_models_dir, 'fraud_detection_models.pkl'))
    print("✅ Fraud detection models trained and saved")
    print()
    
    print("=" * 60)
    print("  ✅ ALL MODELS RETRAINED SUCCESSFULLY")
    print("=" * 60)
    print()
    print("Models are now compatible with:")
    print(f"  - NumPy {np.__version__}")
    print(f"  - Scikit-learn {sklearn.__version__}")
    print()
    print("Next steps:")
    print("  1. Rebuild Docker containers")
    print("  2. Restart the backend service")
    print("  3. Test trust score calculation")
    print()

if __name__ == "__main__":
    main()
