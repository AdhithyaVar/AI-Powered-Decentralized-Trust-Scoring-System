#!/usr/bin/env bash
# =============================================================================
# apply_all_fixes.sh
# Runs inside the Docker environment to apply every remaining fix end-to-end.
#
# Usage (from the project root on Windows PowerShell / Git Bash):
#   cd trust-scoring-system/docker
#   docker-compose up -d --build          # rebuild with new code
#   bash ../apply_all_fixes.sh            # run this script
# =============================================================================

set -e

BACKEND="trust-scoring-backend"

echo "======================================================"
echo "  Trust Scoring System — Applying Remaining Fixes"
echo "======================================================"

# ── Step 1: DB migration (C-3 — add payment_delayed column) ───────────────
echo ""
echo "1/5  Running DB migration (payment_delayed column)..."
docker exec "$BACKEND" python /app/migrate_add_columns.py

# ── Step 2: Regenerate training data (C-1 — non-circular labels) ──────────
echo ""
echo "2/5  Generating realistic training data (5 archetypes, 3000 samples)..."
docker exec "$BACKEND" python -c "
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
print('Done — training data written.')
"

# ── Step 3: Retrain extended ensemble + calibrate confidence (M-3) ────────
echo ""
echo "3/5  Training 5-model ensemble with confidence calibration..."
docker exec "$BACKEND" python -c "
import os, sys
sys.path.insert(0, '/app')
os.chdir('/app')
from app.ml.model_trainer import train_trust_model
results = train_trust_model(use_extended=True)
print('Training complete. Best model:', results.get('best_model'))
print('R2:', results.get('best_r2'))
"

# ── Step 4: Verify IPFS container is healthy ──────────────────────────────
echo ""
echo "4/5  Checking IPFS node health (H-1)..."
docker exec trust-scoring-ipfs ipfs id 2>/dev/null \
  && echo "   ✅ IPFS node is running" \
  || echo "   ⚠️  IPFS container not yet ready — retry in ~30s after 'docker-compose up -d'"

# ── Step 5: Restart backend to pick up new model files ────────────────────
echo ""
echo "5/5  Restarting backend to load new models..."
docker restart "$BACKEND"

echo ""
echo "======================================================"
echo "  All fixes applied successfully!"
echo ""
echo "  Quick verification:"
echo "    curl http://localhost:8000/health"
echo "    curl http://localhost:8000/api/contracts   # should return JSON (H-2)"
echo "    curl http://localhost:8000/api/disputes    # should return JSON (H-2)"
echo "======================================================"
