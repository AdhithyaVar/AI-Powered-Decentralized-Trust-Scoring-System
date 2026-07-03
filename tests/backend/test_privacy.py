"""
Privacy Features Tests
Tests for Zero-Knowledge Proofs and Homomorphic Encryption
"""

import pytest
from backend.app.privacy.zero_knowledge import ZKProof, SecureComputation
from backend.app.privacy.homomorphic_encryption import (
    HomomorphicEncryption,
    PrivacyPreservingTrustScore
)


class TestZeroKnowledgeProofs:
    """Test Zero-Knowledge Proof implementation"""
    
    def test_commitment_generation(self):
        """Test generating commitments"""
        zk = ZKProof()
        
        commitment = zk.generate_commitment(
            secret_value=75,
            user_id=1
        )
        
        assert 'commitment_id' in commitment
        assert 'commitment' in commitment
        assert 'timestamp' in commitment
        assert len(commitment['commitment']) == 64  # SHA256 hash
    
    def test_trust_score_proof_creation(self):
        """Test creating trust score proofs"""
        zk = ZKProof()
        
        # Test proof that score meets threshold
        proof = zk.create_trust_score_proof(
            trust_score=80,
            user_id=1,
            threshold=70
        )
        
        assert proof['meets_threshold'] is True
        assert proof['threshold'] == 70
        assert 'proof_id' in proof
        
        # Test proof that score doesn't meet threshold
        proof2 = zk.create_trust_score_proof(
            trust_score=60,
            user_id=2,
            threshold=70
        )
        
        assert proof2['meets_threshold'] is False
    
    def test_membership_proof(self):
        """Test membership proof generation"""
        zk = ZKProof()
        
        allowed_categories = {1, 2, 3, 4, 5}
        value = 3
        
        proof = zk.generate_membership_proof(value, allowed_categories)
        
        assert 'member_hashes' in proof
        assert 'challenge' in proof
        assert len(proof['member_hashes']) == len(allowed_categories)
        
        # Verify the proof
        is_valid = zk.verify_membership_proof(proof, value)
        assert is_valid is True
    
    def test_invalid_trust_score(self):
        """Test that invalid scores are rejected"""
        zk = ZKProof()
        
        with pytest.raises(ValueError):
            zk.create_trust_score_proof(
                trust_score=150,  # Invalid
                user_id=1,
                threshold=70
            )
    
    def test_proof_verification(self):
        """Test proof verification"""
        zk = ZKProof()
        
        proof = zk.create_trust_score_proof(
            trust_score=85,
            user_id=1,
            threshold=70
        )
        
        # Verify the proof
        result = zk.verify_trust_score_proof(
            proof['proof_id'],
            expected_threshold=70
        )
        
        assert result is True


class TestHomomorphicEncryption:
    """Test Homomorphic Encryption"""
    
    def test_he_initialization(self):
        """Test HE context initialization"""
        he = HomomorphicEncryption()
        assert he.context is not None
        assert he.get_security_level() == 128
    
    def test_encrypt_decrypt_value(self):
        """Test encryption and decryption of single value"""
        he = HomomorphicEncryption()
        
        original_value = 42.5
        encrypted = he.encrypt_value(original_value)
        decrypted = he.decrypt_value(encrypted)
        
        # Allow small floating point error
        assert abs(decrypted - original_value) < 0.1
    
    def test_encrypt_decrypt_vector(self):
        """Test encryption and decryption of vector"""
        he = HomomorphicEncryption()
        
        original_vector = [1.0, 2.0, 3.0, 4.0, 5.0]
        encrypted = he.encrypt_vector(original_vector)
        decrypted = he.decrypt_vector(encrypted)
        
        # Check all values
        for orig, dec in zip(original_vector, decrypted):
            assert abs(orig - dec) < 0.1
    
    def test_homomorphic_addition(self):
        """Test addition on encrypted values"""
        he = HomomorphicEncryption()
        
        val1 = 10.0
        val2 = 20.0
        
        enc1 = he.encrypt_value(val1)
        enc2 = he.encrypt_value(val2)
        
        # Add encrypted values
        enc_sum = he.add_encrypted(enc1, enc2)
        decrypted_sum = he.decrypt_value(enc_sum)
        
        # Check result
        assert abs(decrypted_sum - 30.0) < 0.1
    
    def test_homomorphic_multiplication(self):
        """Test multiplication on encrypted values"""
        he = HomomorphicEncryption()
        
        val1 = 5.0
        val2 = 3.0
        
        enc1 = he.encrypt_value(val1)
        enc2 = he.encrypt_value(val2)
        
        # Multiply encrypted values
        enc_product = he.multiply_encrypted(enc1, enc2)
        decrypted_product = he.decrypt_value(enc_product)
        
        # Check result
        assert abs(decrypted_product - 15.0) < 0.5
    
    def test_scalar_multiplication(self):
        """Test scalar multiplication"""
        he = HomomorphicEncryption()
        
        value = 10.0
        scalar = 3.0
        
        encrypted = he.encrypt_value(value)
        enc_result = he.scalar_multiply(encrypted, scalar)
        decrypted_result = he.decrypt_value(enc_result)
        
        assert abs(decrypted_result - 30.0) < 0.1
    
    def test_mean_computation(self):
        """Test computing mean of encrypted values"""
        he = HomomorphicEncryption()
        
        values = [10.0, 20.0, 30.0, 40.0]
        encrypted_values = [he.encrypt_value(v) for v in values]
        
        enc_mean = he.compute_mean_encrypted(encrypted_values)
        decrypted_mean = he.decrypt_value(enc_mean)
        
        expected_mean = sum(values) / len(values)
        assert abs(decrypted_mean - expected_mean) < 0.5


class TestPrivacyPreservingTrustScore:
    """Test Privacy-Preserving Trust Score Computation"""
    
    def test_encrypt_user_data(self):
        """Test encrypting user trust features"""
        pprs = PrivacyPreservingTrustScore()
        
        features = [0.85, 0.92, 0.78, 0.88]  # completion, quality, etc.
        
        encrypted_data = pprs.encrypt_user_data(features)
        
        assert 'encrypted_features' in encrypted_data
        assert encrypted_data['feature_count'] == 4
    
    def test_threshold_verification(self):
        """Test verifying encrypted score against threshold"""
        pprs = PrivacyPreservingTrustScore()
        
        score = 85.0
        threshold = 70.0
        
        encrypted_score = pprs.he.encrypt_value(score)
        result = pprs.verify_threshold_encrypted(encrypted_score, threshold)
        
        assert result is True


class TestSecureComputation:
    """Test Secure Multi-Party Computation helpers"""
    
    def test_secure_average(self):
        """Test computing average without revealing values"""
        values = [70, 80, 90, 85, 75]
        key = b"test_key"
        
        avg = SecureComputation.compute_average_without_revealing(values, key)
        expected = sum(values) / len(values)
        
        assert abs(avg - expected) < 0.1
    
    def test_secure_comparison(self):
        """Test secure value comparison"""
        key = b"comparison_key"
        
        result1 = SecureComputation.secure_comparison(80, 70, key)
        assert result1 == 'greater'
        
        result2 = SecureComputation.secure_comparison(60, 70, key)
        assert result2 == 'less'
        
        result3 = SecureComputation.secure_comparison(70, 70, key)
        assert result3 == 'equal'


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
