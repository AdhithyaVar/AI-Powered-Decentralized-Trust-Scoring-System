#!/usr/bin/env python3
"""
Quick model retraining script
Trains all models with current library versions
"""

import os
import sys
import warnings
warnings.filterwarnings('ignore')

# Ensure we're in the right directory
sys.path.insert(0, '/app')

print("=" * 60)
print("  RETRAINING ALL ML MODELS")
print("=" * 60)
print()

# Check versions
import numpy as np
import sklearn
print(f"📦 NumPy: {np.__version__}")
print(f"📦 Scikit-learn: {sklearn.__version__}")
print()

# Import required modules
from app.ml.model_trainer import TrustScoringModelTrainer
from app.ml.fraud_detector import FraudDetectionModel
from app.ml.nlp_analyzer import NLPAnalyzer
from app.ml.data_generator import generate_training_data, generate_fraud_training_data

# Create models directory
os.makedirs('/app/trained_models', exist_ok=True)

# 1. Generate training data
print("📊 Generating training data...")
trust_data = generate_training_data(n_samples=2000)
fraud_data = generate_fraud_training_data(n_samples=1500)
print(f"✅ Generated {len(trust_data)} trust samples")
print(f"✅ Generated {len(fraud_data)} fraud samples")
print()

# 2. Train trust scoring models
print("🤖 Training trust scoring models...")
trust_trainer = TrustScoringModelTrainer()
results = trust_trainer.train_and_evaluate(trust_data)
print(f"✅ Best model: {results['best_model_name']}")
print(f"✅ R² Score: {results['best_score']:.4f}")
print()

# 3. Train fraud detection models
print("🛡️ Training fraud detection models...")
fraud_trainer = FraudDetectionModel()
X_fraud = fraud_data.drop(['is_fraud'], axis=1)
y_fraud = fraud_data['is_fraud']
fraud_trainer.train(X_fraud, y_fraud)
fraud_trainer.save_model('/app/trained_models/fraud_detection_models.pkl')
print("✅ Fraud models saved")
print()

# 4. Initialize NLP analyzer (creates the missing nlp_model.pkl)
print("📝 Initializing NLP analyzer...")
nlp = NLPAnalyzer()
# Save it explicitly
import pickle
with open('/app/trained_models/nlp_model.pkl', 'wb') as f:
    pickle.dump({'sentiment_analyzer': nlp.sentiment_analyzer, 'vader': nlp.vader}, f)
print("✅ NLP model saved")
print()

print("=" * 60)
print("  ✅ ALL MODELS TRAINED SUCCESSFULLY")
print("=" * 60)
print()
print("Models saved to: /app/trained_models/")
print("  - trust_scoring_ensemble.pkl")
print("  - fraud_detection_models.pkl")
print("  - nlp_model.pkl")
print("  - model_metadata.json")
print()
print("✅ Ready to use!")
