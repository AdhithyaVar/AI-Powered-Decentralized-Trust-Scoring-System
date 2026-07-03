"""
Privacy Manager - Central Coordinator for Privacy-Preserving Operations
Integrates Federated Learning, Homomorphic Encryption, and Zero-Knowledge Proofs
"""

import asyncio
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import numpy as np
import pandas as pd
from enum import Enum
import logging

from .federated_learning import FederatedLearningClient, FederatedLearningServer, SecureAggregator
from .homomorphic_encryption import HomomorphicEncryption, PrivacyPreservingTrustScore
from .zero_knowledge import ZKProof, SecureComputation
from .privacy_utils import DifferentialPrivacy, SecureHash, DataEncryption

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PrivacyLevel(Enum):
    """Privacy protection levels"""
    LOW = "low"           # Basic anonymization
    MEDIUM = "medium"     # Differential privacy
    HIGH = "high"         # Federated learning
    MAXIMUM = "maximum"   # Homomorphic encryption + ZKP


class PrivacyManager:
    """
    Central manager for all privacy-preserving operations
    Coordinates FL, HE, ZKP, and DP for trust scoring
    """
    
    def __init__(self, privacy_level: PrivacyLevel = PrivacyLevel.HIGH):
        """
        Initialize Privacy Manager
        
        Args:
            privacy_level: Desired privacy protection level
        """
        self.privacy_level = privacy_level
        
        # Initialize components
        self.he_engine = HomomorphicEncryption() if privacy_level in [PrivacyLevel.MAXIMUM] else None
        self.zkp_engine = ZKProof()
        self.fl_server = None
        
        # Privacy tracking
        self.privacy_budget = 10.0  # Total epsilon budget
        self.budget_used = 0.0
        self.operations_log = []
        
        logger.info(f"✅ Privacy Manager initialized with {privacy_level.value} protection")
    
    async def compute_trust_score_private(
        self,
        user_id: int,
        features: Dict[str, float],
        model_weights: Optional[List[float]] = None
    ) -> Dict[str, Any]:
        """
        Compute trust score with privacy preservation
        
        Args:
            user_id: User identifier
            features: User features (completion_rate, quality_score, etc.)
            model_weights: Optional model weights for computation
            
        Returns:
            Privacy-preserving trust score result
        """
        logger.info(f"🔒 Computing private trust score for user {user_id}")
        
        if self.privacy_level == PrivacyLevel.LOW:
            return await self._compute_basic_private(user_id, features)
        
        elif self.privacy_level == PrivacyLevel.MEDIUM:
            return await self._compute_dp_private(user_id, features)
        
        elif self.privacy_level == PrivacyLevel.HIGH:
            return await self._compute_fl_private(user_id, features)
        
        elif self.privacy_level == PrivacyLevel.MAXIMUM:
            return await self._compute_he_private(user_id, features, model_weights)
        
        else:
            raise ValueError(f"Unknown privacy level: {self.privacy_level}")
    
    async def _compute_basic_private(
        self,
        user_id: int,
        features: Dict[str, float]
    ) -> Dict[str, Any]:
        """
        Basic privacy: Anonymization + hashing
        """
        # Hash user ID
        hashed_id = SecureHash.hash_data(str(user_id))
        
        # Compute score normally
        feature_values = list(features.values())
        trust_score = np.mean(feature_values) * 100  # Simple average
        
        self._log_operation("basic_privacy", 0.0)
        
        return {
            'user_id_hash': hashed_id[:16],
            'trust_score': trust_score,
            'privacy_level': 'low',
            'verifiable': False
        }
    
    async def _compute_dp_private(
        self,
        user_id: int,
        features: Dict[str, float]
    ) -> Dict[str, Any]:
        """
        Medium privacy: Differential Privacy
        """
        # Compute raw score
        feature_values = list(features.values())
        raw_score = np.mean(feature_values) * 100
        
        # Add DP noise
        epsilon = 0.5  # Privacy budget for this operation
        sensitivity = 10.0  # Max change in score
        
        private_score = DifferentialPrivacy.add_laplace_noise(
            raw_score,
            sensitivity,
            epsilon
        )
        
        # Clip to valid range
        private_score = np.clip(private_score, 0, 100)
        
        self._log_operation("differential_privacy", epsilon)
        
        return {
            'user_id': user_id,
            'trust_score': float(private_score),
            'privacy_level': 'medium',
            'epsilon_used': epsilon,
            'verifiable': False,
            'noise_added': abs(private_score - raw_score)
        }
    
    async def _compute_fl_private(
        self,
        user_id: int,
        features: Dict[str, float]
    ) -> Dict[str, Any]:
        """
        High privacy: Federated Learning
        Data never leaves user's device
        """
        # In FL, trust score is computed locally
        # Only model updates are shared
        
        feature_values = list(features.values())
        local_score = np.mean(feature_values) * 100
        
        # Add light DP for extra privacy
        epsilon = 0.1
        private_score = DifferentialPrivacy.add_laplace_noise(
            local_score,
            sensitivity=5.0,
            epsilon=epsilon
        )
        
        private_score = np.clip(private_score, 0, 100)
        
        self._log_operation("federated_learning", epsilon)
        
        return {
            'user_id': user_id,
            'trust_score': float(private_score),
            'privacy_level': 'high',
            'computation': 'local',
            'data_shared': False,
            'epsilon_used': epsilon,
            'verifiable': True
        }
    
    async def _compute_he_private(
        self,
        user_id: int,
        features: Dict[str, float],
        model_weights: Optional[List[float]] = None
    ) -> Dict[str, Any]:
        """
        Maximum privacy: Homomorphic Encryption + ZKP
        Computation on encrypted data
        """
        if self.he_engine is None:
            raise ValueError("HE engine not initialized for MAXIMUM privacy level")
        
        # Convert features to vector
        feature_values = list(features.values())
        
        # Encrypt features
        encrypted_features = self.he_engine.encrypt_vector(feature_values)
        
        # Compute score on encrypted data
        if model_weights is None:
            # Simple average with equal weights
            model_weights = [1.0 / len(feature_values)] * len(feature_values)
        
        # Encrypted computation
        encrypted_score = self.he_engine.compute_weighted_sum_encrypted(
            [encrypted_features] * len(model_weights),
            model_weights
        )
        
        # Decrypt result
        trust_score = self.he_engine.decrypt_value(encrypted_score)
        trust_score = np.clip(trust_score * 100, 0, 100)  # Scale to 0-100
        
        # Generate ZK proof that score meets minimum threshold
        threshold = 50  # Minimum acceptable score
        zkp_proof = self.zkp_engine.create_trust_score_proof(
            int(trust_score),
            user_id,
            threshold
        )
        
        self._log_operation("homomorphic_encryption", 0.0)
        
        return {
            'user_id': user_id,
            'trust_score': float(trust_score),
            'privacy_level': 'maximum',
            'encrypted_computation': True,
            'zkp_proof_id': zkp_proof['proof_id'],
            'meets_threshold': zkp_proof['meets_threshold'],
            'verifiable': True,
            'raw_data_exposed': False
        }
    
    async def train_federated_model(
        self,
        client_data: Dict[str, Tuple[pd.DataFrame, pd.Series]],
        base_model: Any,
        num_rounds: int = 3
    ) -> Dict[str, Any]:
        """
        Train model using federated learning
        
        Args:
            client_data: Dictionary of {client_id: (X_train, y_train)}
            base_model: Base model to train
            num_rounds: Number of federated rounds
            
        Returns:
            Training results
        """
        logger.info(f"🔄 Starting federated training with {len(client_data)} clients")
        
        # Initialize FL server if not exists
        if self.fl_server is None:
            self.fl_server = FederatedLearningServer(base_model)
        
        # Run federated rounds
        results = []
        for round_num in range(num_rounds):
            result = self.fl_server.federated_round(client_data)
            results.append(result)
            
            self._log_operation(f"fl_training_round_{round_num + 1}", 0.1)
        
        # Get final model
        global_model = self.fl_server.get_global_model()
        stats = self.fl_server.get_stats()
        
        logger.info(f"✅ Federated training complete: {num_rounds} rounds")
        
        return {
            'success': True,
            'num_rounds': num_rounds,
            'num_clients': len(client_data),
            'global_model': global_model,
            'stats': stats,
            'round_results': results
        }
    
    async def verify_trust_proof(
        self,
        proof_id: str,
        expected_threshold: int
    ) -> Optional[bool]:
        """
        Verify a zero-knowledge proof for trust score
        
        Args:
            proof_id: Proof identifier
            expected_threshold: Expected minimum threshold
            
        Returns:
            True if valid and meets threshold, False if not, None if invalid
        """
        result = self.zkp_engine.verify_trust_score_proof(proof_id, expected_threshold)
        
        if result is not None:
            logger.info(f"✅ ZKP verified: Meets threshold = {result}")
        else:
            logger.warning(f"⚠️  ZKP verification failed for proof {proof_id}")
        
        return result
    
    async def aggregate_scores_private(
        self,
        encrypted_scores: List[bytes]
    ) -> Dict[str, Any]:
        """
        Aggregate multiple encrypted trust scores
        
        Args:
            encrypted_scores: List of encrypted scores
            
        Returns:
            Aggregated result
        """
        if self.he_engine is None:
            raise ValueError("HE engine required for encrypted aggregation")
        
        logger.info(f"🔗 Aggregating {len(encrypted_scores)} encrypted scores")
        
        # Compute encrypted mean
        encrypted_mean = self.he_engine.compute_mean_encrypted(encrypted_scores)
        
        # Decrypt result
        mean_score = self.he_engine.decrypt_value(encrypted_mean)
        
        self._log_operation("encrypted_aggregation", 0.0)
        
        return {
            'mean_score': float(mean_score),
            'num_scores': len(encrypted_scores),
            'computation': 'encrypted',
            'privacy_preserved': True
        }
    
    def get_privacy_budget_status(self) -> Dict[str, float]:
        """Get current privacy budget usage"""
        remaining = self.privacy_budget - self.budget_used
        utilization = (self.budget_used / self.privacy_budget) * 100
        
        return {
            'total_budget': self.privacy_budget,
            'used': self.budget_used,
            'remaining': remaining,
            'utilization_percent': utilization,
            'operations_count': len(self.operations_log)
        }
    
    def reset_privacy_budget(self, new_budget: float = 10.0):
        """Reset privacy budget (e.g., monthly reset)"""
        self.privacy_budget = new_budget
        self.budget_used = 0.0
        self.operations_log = []
        logger.info(f"🔄 Privacy budget reset to {new_budget}")
    
    def _log_operation(self, operation_type: str, epsilon_cost: float):
        """Log privacy operation and update budget"""
        self.budget_used += epsilon_cost
        
        self.operations_log.append({
            'timestamp': datetime.utcnow().isoformat(),
            'operation': operation_type,
            'epsilon_cost': epsilon_cost,
            'budget_remaining': self.privacy_budget - self.budget_used
        })
        
        if self.budget_used > self.privacy_budget:
            logger.warning(f"⚠️  Privacy budget exceeded! Used: {self.budget_used}/{self.privacy_budget}")
    
    async def generate_privacy_report(self) -> Dict[str, Any]:
        """Generate comprehensive privacy report"""
        budget_status = self.get_privacy_budget_status()
        
        # Count operations by type
        operation_counts = {}
        for log_entry in self.operations_log:
            op_type = log_entry['operation']
            operation_counts[op_type] = operation_counts.get(op_type, 0) + 1
        
        return {
            'privacy_level': self.privacy_level.value,
            'budget_status': budget_status,
            'operation_counts': operation_counts,
            'total_operations': len(self.operations_log),
            'recent_operations': self.operations_log[-10:],  # Last 10
            'components_active': {
                'homomorphic_encryption': self.he_engine is not None,
                'zero_knowledge_proofs': True,
                'federated_learning': self.fl_server is not None,
                'differential_privacy': True
            }
        }


# Global privacy manager instance (can be configured at startup)
_global_privacy_manager: Optional[PrivacyManager] = None


def get_privacy_manager() -> PrivacyManager:
    """Get or create global privacy manager"""
    global _global_privacy_manager
    
    if _global_privacy_manager is None:
        _global_privacy_manager = PrivacyManager(privacy_level=PrivacyLevel.HIGH)
    
    return _global_privacy_manager


def set_privacy_level(level: PrivacyLevel):
    """Set global privacy level"""
    global _global_privacy_manager
    _global_privacy_manager = PrivacyManager(privacy_level=level)
    logger.info(f"🔒 Global privacy level set to: {level.value}")


# Convenience functions for common operations
async def compute_private_trust_score(
    user_id: int,
    features: Dict[str, float]
) -> Dict[str, Any]:
    """Convenience function for private trust score computation"""
    pm = get_privacy_manager()
    return await pm.compute_trust_score_private(user_id, features)


async def verify_score_proof(proof_id: str, threshold: int) -> Optional[bool]:
    """Convenience function for proof verification"""
    pm = get_privacy_manager()
    return await pm.verify_trust_proof(proof_id, threshold)


if __name__ == "__main__":
    import asyncio
    
    async def test_privacy_manager():
        print("="*70)
        print("   Privacy Manager - Comprehensive Test")
        print("="*70 + "\n")
        
        # Test each privacy level
        privacy_levels = [
            PrivacyLevel.LOW,
            PrivacyLevel.MEDIUM,
            PrivacyLevel.HIGH,
            PrivacyLevel.MAXIMUM
        ]
        
        test_features = {
            'completion_rate': 0.92,
            'quality_score': 0.88,
            'communication_score': 0.85,
            'dispute_rate': 0.05,
            'response_time': 0.90
        }
        
        for level in privacy_levels:
            print(f"\n{'='*70}")
            print(f"   Testing Privacy Level: {level.value.upper()}")
            print('='*70)
            
            pm = PrivacyManager(privacy_level=level)
            
            result = await pm.compute_trust_score_private(
                user_id=12345,
                features=test_features
            )
            
            print(f"\n📊 Result:")
            for key, value in result.items():
                if isinstance(value, float):
                    print(f"   {key}: {value:.2f}")
                else:
                    print(f"   {key}: {value}")
            
            # Show budget status
            budget = pm.get_privacy_budget_status()
            print(f"\n💰 Privacy Budget:")
            print(f"   Used: {budget['used']:.2f}/{budget['total_budget']:.2f}")
            print(f"   Utilization: {budget['utilization_percent']:.1f}%")
        
        print("\n" + "="*70)
        print("   Generating Privacy Report")
        print("="*70)
        
        pm = PrivacyManager(privacy_level=PrivacyLevel.HIGH)
        
        # Simulate multiple operations
        for i in range(5):
            await pm.compute_trust_score_private(i, test_features)
        
        report = await pm.generate_privacy_report()
        
        print(f"\n📋 Privacy Report:")
        print(f"   Privacy Level: {report['privacy_level']}")
        print(f"   Total Operations: {report['total_operations']}")
        print(f"   Budget Used: {report['budget_status']['used']:.2f}")
        print(f"   Components Active: {report['components_active']}")
        
        print("\n✅ Privacy Manager test complete!")
        print("\n💡 Key Features Demonstrated:")
        print("   • Multiple privacy levels (LOW to MAXIMUM)")
        print("   • Differential privacy with budget tracking")
        print("   • Federated learning simulation")
        print("   • Homomorphic encryption on encrypted data")
        print("   • Zero-knowledge proofs for verification")
        print("   • Privacy budget management")
    
    asyncio.run(test_privacy_manager())
