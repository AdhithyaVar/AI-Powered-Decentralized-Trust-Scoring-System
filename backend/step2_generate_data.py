"""Step 2: Generate training data inside Docker container."""
import os, sys
sys.path.insert(0, '/app')
os.chdir('/app')
from app.ml.data_generator import TrustDataGenerator
os.makedirs('/app/data', exist_ok=True)
gen = TrustDataGenerator(n_samples=3000)
X, y = gen.generate_training_data()
X = gen.add_categorical_corruption(X, 0.03)
gen.save_data(X, y, '/app/data/trust_training_data.csv')
gen.generate_test_scenarios().to_csv('/app/data/test_scenarios.csv', index=False)
print('Done - 3000 training samples written to /app/data/trust_training_data.csv')
