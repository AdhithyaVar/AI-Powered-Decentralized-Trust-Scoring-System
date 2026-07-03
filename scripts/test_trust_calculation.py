#!/usr/bin/env python3
"""
Trust Score Calculation Test
Tests the fallback trust scoring when ML models aren't available
"""

import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from app.database import SessionLocal
from app.services.trust_service import TrustService

def test_trust_calculation():
    """Test trust score calculation"""
    print("="*60)
    print("   Testing Trust Score Calculation")
    print("="*60 + "\n")
    
    db = SessionLocal()
    trust_service = TrustService(db)
    
    print(f"📊 ML Models Loaded: {trust_service.models_loaded}")
    if not trust_service.models_loaded:
        print("   Using fallback rule-based calculation\n")
    
    # Test with user ID 1 (johnfreelancer)
    user_id = 1
    
    try:
        print(f"🧮 Calculating trust score for user {user_id}...")
        
        trust_score = trust_service.calculate_and_store_trust_score(
            user_id=user_id,
            include_explanation=True
        )
        
        print(f"\n✅ Trust Score Calculated Successfully!")
        print(f"\n📈 Results:")
        print(f"   Score: {trust_score.trust_score:.1f} / 100")
        print(f"   Category: {trust_score.score_category}")
        print(f"   Confidence: {trust_score.confidence:.1f}%")
        print(f"   Communication: {trust_score.communication_score:.1f}")
        print(f"   Fraud Risk: {trust_score.fraud_risk_level} ({trust_score.fraud_risk_score:.1f})")
        print(f"   Model Used: {trust_score.model_used}")
        print(f"   Processing Time: {trust_score.processing_time_ms:.2f}ms")
        
        if trust_score.explanation:
            print(f"\n💡 Explanation:")
            print(f"   {trust_score.explanation}")
        
        print(f"\n{'='*60}")
        print("✅ TEST PASSED - Trust score calculation working!")
        print(f"{'='*60}\n")
        
        return True
        
    except Exception as e:
        print(f"\n❌ TEST FAILED")
        print(f"   Error: {str(e)}")
        print(f"\n{'='*60}\n")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        db.close()

if __name__ == "__main__":
    success = test_trust_calculation()
    sys.exit(0 if success else 1)
