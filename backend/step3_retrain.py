"""Step 3: Retrain extended ensemble with confidence calibration inside Docker."""
import os, sys
sys.path.insert(0, '/app')
os.chdir('/app')
from app.ml.model_trainer import train_trust_model
results = train_trust_model(use_extended=True)
print('\n=== TRAINING COMPLETE ===')
print(f"Best model : {results.get('best_model')}")
print(f"Best R2    : {round(results.get('best_r2', 0), 4)}")
weights = results.get('ensemble_weights', {})
print("Ensemble weights:")
for name, w in sorted(weights.items(), key=lambda x: -x[1]):
    print(f"  {name:20s}: {w:.3f}")
