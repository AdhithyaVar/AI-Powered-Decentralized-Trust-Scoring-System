#!/usr/bin/env python3
"""
Complete Phase II Model Training
Trains all ML models: Trust Scoring, NLP, and Fraud Detection
"""

import sys
import os
import pandas as pd
import numpy as np

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

def main():
    print("="*70)
    print("   🚀 PHASE II - Complete ML Model Training")
    print("="*70 + "\n")
    
    # Import modules
    from backend.app.ml.data_generator import TrustDataGenerator
    from backend.app.ml.model_trainer import TrustScoringModel
    from backend.app.ml.fraud_detector import FraudDetector
    from backend.app.ml.nlp_analyzer import SentimentAnalyzer
    
    # Setup paths
    data_dir = os.path.join(os.path.dirname(__file__), 'backend', 'data')
    models_dir = os.path.join(os.path.dirname(__file__), 'backend', 'trained_models')
    os.makedirs(data_dir, exist_ok=True)
    os.makedirs(models_dir, exist_ok=True)
    
    # ===================================================================
    # STEP 1: Generate Training Data
    # ===================================================================
    print("STEP 1: Generate Training Data")
    print("-" * 70)
    
    generator = TrustDataGenerator(n_samples=3000)  # More data for better models
    X, y = generator.generate_training_data()
    
    # Add corruption for robustness
    X = generator.add_categorical_corruption(X, corruption_rate=0.03)
    
    # Save data
    generator.save_data(X, y, os.path.join(data_dir, 'trust_training_data.csv'))
    
    # Generate test scenarios
    test_scenarios = generator.generate_test_scenarios()
    test_scenarios.to_csv(os.path.join(data_dir, 'test_scenarios.csv'), index=False)
    
    print("\n✅ Training data generated!\n")
    
    # ===================================================================
    # STEP 2: Train Trust Scoring Model
    # ===================================================================
    print("STEP 2: Train ML Trust Scoring Model")
    print("-" * 70)
    
    # Load data
    data = pd.read_csv(os.path.join(data_dir, 'trust_training_data.csv'))
    X_train = data.drop('trust_score', axis=1)
    y_train = data['trust_score']
    
    # Train model
    trust_model = TrustScoringModel()
    results = trust_model.train(X_train, y_train)
    
    # Save models
    trust_model.save_models(models_dir)
    
    print(f"\n🏆 Best Trust Model: {results['best_model']}")
    print(f"📊 R² Score: {results['best_r2']:.4f}")
    
    # Test on scenarios
    print("\n🧪 Testing on scenarios...")
    scenarios = pd.read_csv(os.path.join(data_dir, 'test_scenarios.csv'))
    X_test = scenarios.drop('expected_score', axis=1)
    y_expected = scenarios['expected_score']
    
    predictions, confidence = trust_model.predict_with_confidence(X_test)
    
    print("\n   Scenario Results:")
    scenario_names = ['Excellent', 'Average', 'Poor', 'New User']
    for i in range(len(scenarios)):
        print(f"   {scenario_names[i]:12s}: Expected={y_expected.iloc[i]:5.1f}, "
              f"Predicted={predictions[i]:5.1f}, Confidence={confidence[i]:5.1f}%")
    
    print("\n✅ Trust scoring model trained!\n")
    
    # ===================================================================
    # STEP 3: Train Fraud Detection Model
    # ===================================================================
    print("STEP 3: Train Fraud Detection Model")
    print("-" * 70)
    
    # Use same features for fraud detection
    fraud_detector = FraudDetector()
    fraud_detector.train(X_train)
    
    # Save model
    fraud_detector.save_models(models_dir)
    
    # Test on suspicious example
    print("\n🔍 Testing fraud detection...")
    suspicious_user = pd.DataFrame([{
        'on_time_delivery_rate': 0.3,
        'project_completion_rate': 0.4,
        'avg_quality_rating': 2.0,
        'quality_consistency': 0.3,
        'avg_communication_rating': 2.5,
        'avg_response_time': 30.0,
        'avg_messages_per_project': 5,
        'dispute_rate': 0.4,
        'payment_delay_rate': 0.3,
        'revision_rate': 0.6,
        'total_projects': 10,
        'total_value_handled': 1000,
        'avg_project_value': 100,
        'account_age_days': 30,
        'profile_completeness': 0.4,
        'is_verified': 0,
        'avg_rating': 2.2,
        'high_value_project_ratio': 0.1
    }])
    
    fraud_result = fraud_detector.predict_fraud(suspicious_user)
    print(f"   Risk Level: {fraud_result['risk_level']}")
    print(f"   Fraud Score: {fraud_result['fraud_score']:.1f}/100")
    print(f"   Suspicious Patterns: {len(fraud_result['suspicious_patterns'])}")
    
    print("\n✅ Fraud detection model trained!\n")
    
    # ===================================================================
    # STEP 4: Test NLP Sentiment Analysis
    # ===================================================================
    print("STEP 4: NLP Sentiment Analysis")
    print("-" * 70)
    
    sentiment_analyzer = SentimentAnalyzer()
    
    test_messages = [
        "Excellent work! Very professional and delivered on time.",
        "Thanks! I'm glad you're happy with the results.",
        "The quality could be better, needs some improvements.",
        "I'll make the revisions right away.",
        "Perfect! This is exactly what I wanted."
    ]
    
    print("\n🗨️  Analyzing conversation...")
    for msg in test_messages[:3]:  # Show first 3
        result = sentiment_analyzer.analyze_text(msg)
        print(f"   {result['emoji']} {msg[:50]}...")
        print(f"      Sentiment: {result['sentiment']:8s} (Confidence: {result['confidence']:.2f})")
    
    # Calculate communication quality
    quality = sentiment_analyzer.calculate_communication_quality(test_messages)
    print(f"\n   Communication Quality Score: {quality:.1f}/100")
    
    print("\n✅ NLP sentiment analysis ready!\n")
    
    # ===================================================================
    # STEP 5: Create Model Metadata
    # ===================================================================
    print("STEP 5: Generate Model Metadata")
    print("-" * 70)
    
    import json
    from datetime import datetime
    
    metadata = {
        "training_date": datetime.utcnow().isoformat(),
        "models": {
            "trust_scoring": {
                "best_model": results['best_model'],
                "r2_score": results['best_r2'],
                "features": list(X_train.columns),
                "training_samples": len(X_train)
            },
            "fraud_detection": {
                "algorithm": "IsolationForest + OneClassSVM",
                "contamination": 0.1,
                "training_samples": len(X_train)
            },
            "nlp_sentiment": {
                "algorithm": "VADER",
                "ready": True
            }
        },
        "phase": "II",
        "version": "2.0",
        "status": "production_ready"
    }
    
    metadata_path = os.path.join(models_dir, 'model_metadata.json')
    with open(metadata_path, 'w') as f:
        json.dump(metadata, f, indent=2)
    
    print(f"💾 Saved metadata to: {metadata_path}")
    
    # ===================================================================
    # Final Summary
    # ===================================================================
    print("\n" + "="*70)
    print("   ✅ PHASE II MODEL TRAINING COMPLETE!")
    print("="*70)
    
    print(f"\n📁 Models Location: {models_dir}")
    print("\n📊 Trained Models:")
    print("   1. Trust Scoring Ensemble")
    print(f"      - Best Model: {results['best_model']}")
    print(f"      - R² Score: {results['best_r2']:.4f}")
    print(f"      - File: trust_scoring_ensemble.pkl")
    
    print("\n   2. Fraud Detection")
    print(f"      - Algorithm: IsolationForest + OneClassSVM")
    print(f"      - File: fraud_detection_models.pkl")
    
    print("\n   3. NLP Sentiment Analysis")
    print(f"      - Algorithm: VADER")
    print(f"      - File: (built-in, no training needed)")
    
    print("\n🔧 Next Steps:")
    print("   1. Restart Docker backend:")
    print("      cd docker && docker-compose restart backend")
    print()
    print("   2. Test ML predictions:")
    print("      http://localhost/trust-score")
    print("      Click 'Recalculating...' - should show 'Model Used: ensemble'")
    print()
    print("   3. Test blockchain storage:")
    print("      python -m backend.app.blockchain.blockchain")
    print()
    print("   4. Verify fraud detection:")
    print("      python -m backend.app.ml.fraud_detector")
    
    print("\n🎉 Your system now has:")
    print("   ✅ ML-based trust scoring")
    print("   ✅ Fraud detection")
    print("   ✅ NLP sentiment analysis")
    print("   ✅ Custom blockchain ready")
    
    print("\n🚀 Phase II implementation is COMPLETE!")
    print("="*70 + "\n")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
