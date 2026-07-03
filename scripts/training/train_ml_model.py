#!/usr/bin/env python3
"""
Quick Start: Train ML Trust Scoring Model
Run this script to generate data and train the model
"""

import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

def main():
    print("="*70)
    print("   🚀 Trust Scoring ML Model - Quick Start Training")
    print("="*70 + "\n")
    
    # Step 1: Generate training data
    print("STEP 1: Generate Training Data")
    print("-" * 70)
    from backend.app.ml.data_generator import TrustDataGenerator
    
    generator = TrustDataGenerator(n_samples=2000)
    X, y = generator.generate_training_data()
    
    # Add corruption for robustness
    X = generator.add_categorical_corruption(X, corruption_rate=0.03)
    
    # Create data directory
    data_dir = os.path.join(os.path.dirname(__file__), 'backend', 'data')
    os.makedirs(data_dir, exist_ok=True)
    
    # Save data
    generator.save_data(X, y, os.path.join(data_dir, 'trust_training_data.csv'))
    
    # Generate test scenarios
    test_scenarios = generator.generate_test_scenarios()
    test_scenarios.to_csv(os.path.join(data_dir, 'test_scenarios.csv'), index=False)
    
    print("\n✅ Training data generated successfully!\n")
    
    # Step 2: Train models
    print("STEP 2: Train ML Models")
    print("-" * 70)
    from backend.app.ml.model_trainer import TrustScoringModel
    import pandas as pd
    
    # Load data
    data = pd.read_csv(os.path.join(data_dir, 'trust_training_data.csv'))
    X_train = data.drop('trust_score', axis=1)
    y_train = data['trust_score']
    
    # Train model
    model = TrustScoringModel()
    results = model.train(X_train, y_train)
    
    # Save models
    models_dir = os.path.join(os.path.dirname(__file__), 'backend', 'trained_models')
    model.save_models(models_dir)
    
    print("\n✅ Models trained and saved successfully!\n")
    
    # Step 3: Test models
    print("STEP 3: Test Models on Scenarios")
    print("-" * 70)
    
    scenarios = pd.read_csv(os.path.join(data_dir, 'test_scenarios.csv'))
    X_test = scenarios.drop('expected_score', axis=1)
    y_expected = scenarios['expected_score']
    
    predictions, confidence = model.predict_with_confidence(X_test)
    
    print("\nScenario Test Results:")
    print("-" * 70)
    scenario_names = ['Excellent Freelancer', 'Average Freelancer', 'Poor Freelancer', 'New User']
    
    for i in range(len(scenarios)):
        print(f"\n{scenario_names[i]}:")
        print(f"  Expected Score:  {y_expected.iloc[i]:.1f}")
        print(f"  Predicted Score: {predictions[i]:.1f}")
        print(f"  Confidence:      {confidence[i]:.1f}%")
        
        # Show category
        score = predictions[i]
        if score >= 80:
            category = "Excellent"
        elif score >= 65:
            category = "Good"
        elif score >= 50:
            category = "Average"
        elif score >= 35:
            category = "Below Average"
        else:
            category = "Poor"
        
        print(f"  Category:        {category}")
    
    # Final summary
    print("\n" + "="*70)
    print("✅ ML MODEL TRAINING COMPLETE!")
    print("="*70)
    print(f"\n📊 Best Model: {results['best_model']}")
    print(f"📈 R² Score: {results['best_r2']:.4f}")
    print(f"\n💾 Models Location: {models_dir}")
    print("\n🔧 Next Steps:")
    print("   1. Restart Docker backend: docker-compose restart backend")
    print("   2. Test in browser: http://localhost/trust-score")
    print("   3. Click 'Recalculating...' to see ML predictions!")
    print("\n🎉 Your ML model is ready to use!")
    

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
