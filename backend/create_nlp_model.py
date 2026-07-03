#!/usr/bin/env python3
"""
Create NLP model pickle file
"""
import pickle
import os
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

print("Creating NLP model...")

# Create the VADER analyzer
vader = SentimentIntensityAnalyzer()

# Create the NLP model structure
nlp_model = {
    'sentiment_analyzer': vader,
    'vader': vader,
    'version': '1.0',
    'algorithm': 'VADER'
}

# Save to trained_models directory
models_dir = os.path.dirname(os.path.abspath(__file__))
models_path = os.path.join(models_dir, 'trained_models', 'nlp_model.pkl')

with open(models_path, 'wb') as f:
    pickle.dump(nlp_model, f)

print(f"✅ NLP model saved to: {models_path}")

# Verify it can be loaded
with open(models_path, 'rb') as f:
    loaded = pickle.load(f)
    print(f"✅ Model verified - keys: {list(loaded.keys())}")
