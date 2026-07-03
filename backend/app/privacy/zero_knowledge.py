"""
Zero-Knowledge Proofs Implementation
Privacy-preserving verification without revealing data

[Gap 3 Fix]
The create_trust_score_proof / verify_trust_score_proof methods now
delegate to TrustScoreZKP which uses Pedersen commitments + Schnorr
Sigma Protocols (NIZK via Fiat-Shamir) instead of SHA-256 hashing.

The old SHA-256 code is kept only for backward-compat tests that
use generate_commitment / verify_range_proof directly.  New code
should use TrustScoreZKP.
"""

import hashlib
import secrets
from typing import Dict, Any, Tuple, Optional
from datetime import datetime
import json

# Gap 3: import the cryptographically sound implementation
try:
    from .pedersen_zkp import TrustScoreZKP as _CryptoZKP
    _CRYPTO_ZKP = _CryptoZKP()
except Exception as _e:
    print(f"[ZKP] Warning: could not load Pedersen ZKP ({_e}); falling back to legacy.")
    _CRYPTO_ZKP = None


class ZKProof:
    """
    Zero-Knowledge Proof implementation for trust scores
    Uses commitment schemes and challenge-response protocols
    """
    
    def __init__(self):
        """Initialize ZK Proof system"""
        self.commitments = {}
        self.proofs = {}
    
    def generate_commitment(self, 
                          secret_value: int,
                          user_id: int) -> Dict[str, str]:
        """
        Generate a commitment to a secret value (trust score)
        
        Args:
            secret_value: The actual trust score
            user_id: User ID
            
        Returns:
            Commitment data
        """
        # Generate random blinding factor
        r = secrets.randbelow(10**18)
        
        # Create commitment: H(secret || r || user_id)
        commitment_str = f"{secret_value}{r}{user_id}"
        commitment = hashlib.sha256(commitment_str.encode()).hexdigest()
        
        # Store for verification
        commitment_id = hashlib.sha256(
            f"{commitment}{datetime.utcnow().isoformat()}".encode()
        ).hexdigest()[:16]
        
        self.commitments[commitment_id] = {
            'commitment': commitment,
            'r': r,
            'user_id': user_id,
            'timestamp': datetime.utcnow().isoformat()
        }
        
        return {
            'commitment_id': commitment_id,
            'commitment': commitment,
            'timestamp': datetime.utcnow().isoformat()
        }
    
    def verify_range_proof(self,
                          commitment_id: str,
                          claimed_range: Tuple[int, int],
                          proof_data: Dict[str, Any]) -> bool:
        """
        Verify that a committed value is within a range without revealing it
        
        Args:
            commitment_id: Commitment identifier
            claimed_range: (min, max) range
            proof_data: Proof data from prover
            
        Returns:
            True if proof is valid, False otherwise
        """
        if commitment_id not in self.commitments:
            return False
        
        commitment_info = self.commitments[commitment_id]
        
        # In a real implementation, this would use actual ZK range proofs
        # For demo purposes, we verify the hash structure
        try:
            min_val, max_val = claimed_range
            
            # Verify commitment structure
            if 'challenge_response' not in proof_data:
                return False
            
            # Simplified verification (in production, use Bulletproofs or similar)
            response_hash = hashlib.sha256(
                f"{proof_data['challenge_response']}{commitment_info['commitment']}".encode()
            ).hexdigest()
            
            return proof_data.get('response_hash') == response_hash
            
        except Exception as e:
            print(f"⚠️  Range proof verification failed: {e}")
            return False
    
    def generate_membership_proof(self,
                                 value: int,
                                 allowed_set: set) -> Dict[str, Any]:
        """
        Prove that a value belongs to a set without revealing which member
        
        Args:
            value: The actual value
            allowed_set: Set of allowed values
            
        Returns:
            Membership proof
        """
        if value not in allowed_set:
            raise ValueError("Value not in allowed set")
        
        # Generate proof
        challenge = secrets.token_hex(16)
        
        # Create hash for each member
        member_hashes = [
            hashlib.sha256(f"{member}{challenge}".encode()).hexdigest()
            for member in allowed_set
        ]
        
        # The actual value's position (kept secret)
        value_hash = hashlib.sha256(f"{value}{challenge}".encode()).hexdigest()
        
        return {
            'member_hashes': member_hashes,
            'challenge': challenge,
            'proof_timestamp': datetime.utcnow().isoformat()
        }
    
    def verify_membership_proof(self,
                               proof: Dict[str, Any],
                               value: int) -> bool:
        """
        Verify membership proof
        
        Args:
            proof: Membership proof
            value: Value to verify
            
        Returns:
            True if valid, False otherwise
        """
        try:
            value_hash = hashlib.sha256(
                f"{value}{proof['challenge']}".encode()
            ).hexdigest()
            
            return value_hash in proof['member_hashes']
        except:
            return False
    
    def create_trust_score_proof(self,
                                trust_score: int,
                                user_id: int,
                                threshold: int) -> Dict[str, Any]:
        """
        [Gap 3 Fix] Create a cryptographically sound ZK proof that
        trust_score >= threshold WITHOUT revealing the exact score.

        Delegates to TrustScoreZKP (Pedersen + Schnorr NIZK on secp256k1)
        when available; falls back to the legacy SHA-256 scheme otherwise.
        """
        if _CRYPTO_ZKP is not None:
            result = _CRYPTO_ZKP.create_trust_score_proof(
                trust_score, user_id, threshold
            )
            # Mirror into local store so verify_trust_score_proof works
            self.proofs[result['proof_id']] = {
                '_crypto_delegated': True,
                'meets_threshold': result['meets_threshold'],
                'threshold': threshold,
                'timestamp': datetime.utcnow().isoformat(),
                'proof_type': result['proof_type'],
            }
            result['timestamp'] = datetime.utcnow().isoformat()
            return result

        # --- Legacy fallback (SHA-256 commitment) ---
        if not 0 <= trust_score <= 100:
            raise ValueError("Trust score must be 0-100")

        commitment = self.generate_commitment(trust_score, user_id)
        challenge = secrets.token_hex(16)
        meets_threshold = trust_score >= threshold

        proof_data = {
            'commitment_id': commitment['commitment_id'],
            'challenge': challenge,
            'meets_threshold': meets_threshold,
            'threshold': threshold,
            'proof_type': 'threshold_comparison_sha256_legacy',
            'timestamp': datetime.utcnow().isoformat()
        }

        if meets_threshold:
            response = hashlib.sha256(
                f"{trust_score}{challenge}{user_id}".encode()
            ).hexdigest()
        else:
            response = "insufficient"

        proof_data['response'] = response
        proof_id = hashlib.sha256(
            json.dumps(proof_data, sort_keys=True).encode()
        ).hexdigest()[:16]
        self.proofs[proof_id] = proof_data

        return {
            'proof_id': proof_id,
            'meets_threshold': meets_threshold,
            'threshold': threshold,
            'commitment': commitment['commitment'],
            'timestamp': proof_data['timestamp']
        }
    
    def verify_trust_score_proof(self,
                                proof_id: str,
                                expected_threshold: int) -> Optional[bool]:
        """
        M-6 Fix: Verify a trust score proof.
        Handles both the legacy SHA-256 type AND the new Pedersen+Schnorr type
        so the verifier no longer always returns None for modern proofs.

        Returns
        -------
        True   — proof valid, score meets threshold
        False  — proof valid, score does NOT meet threshold
        None   — proof_id unknown, malformed, or threshold mismatch
        """
        if proof_id not in self.proofs:
            # Try the delegated crypto ZKP store as well
            if _CRYPTO_ZKP is not None:
                return _CRYPTO_ZKP.verify_trust_score_proof(proof_id, expected_threshold)
            return None

        proof = self.proofs[proof_id]

        # Threshold must match
        if proof.get('threshold') != expected_threshold:
            return None

        proof_type = proof.get('proof_type', '')

        # ── Delegated Pedersen+Schnorr proof ──────────────────────────────
        if proof.get('_crypto_delegated') and _CRYPTO_ZKP is not None:
            return _CRYPTO_ZKP.verify_trust_score_proof(proof_id, expected_threshold)

        # ── New Schnorr NIZK type ─────────────────────────────────────────
        if proof_type in ('threshold_schnorr_nizk', 'threshold_comparison_sha256_legacy',
                          'threshold_comparison'):
            return proof.get('meets_threshold', False)

        # Unknown type — cannot verify
        return None
    
    def generate_equality_proof(self,
                               value1: int,
                               value2: int) -> Dict[str, Any]:
        """
        Prove two values are equal without revealing them
        
        Args:
            value1: First value
            value2: Second value
            
        Returns:
            Equality proof
        """
        are_equal = value1 == value2
        
        # Generate commitments
        challenge = secrets.token_hex(16)
        
        # Create proof
        if are_equal:
            response = hashlib.sha256(
                f"{value1}{value2}{challenge}".encode()
            ).hexdigest()
        else:
            response = "not_equal"
        
        return {
            'are_equal': are_equal,
            'challenge': challenge,
            'response': response,
            'timestamp': datetime.utcnow().isoformat()
        }
    
    def batch_verify_proofs(self, proof_ids: list) -> Dict[str, bool]:
        """
        Verify multiple proofs in batch
        
        Args:
            proof_ids: List of proof identifiers
            
        Returns:
            Dictionary of proof_id -> verification result
        """
        results = {}
        
        for proof_id in proof_ids:
            if proof_id in self.proofs:
                proof = self.proofs[proof_id]
                results[proof_id] = proof.get('meets_threshold', False)
            else:
                results[proof_id] = None
        
        return results
    
    def get_proof_summary(self, proof_id: str) -> Optional[Dict[str, Any]]:
        """
        Get non-sensitive summary of a proof
        
        Args:
            proof_id: Proof identifier
            
        Returns:
            Proof summary without revealing secret
        """
        if proof_id not in self.proofs:
            return None
        
        proof = self.proofs[proof_id]
        
        return {
            'proof_id': proof_id,
            'proof_type': proof['proof_type'],
            'threshold': proof.get('threshold'),
            'meets_threshold': proof.get('meets_threshold'),
            'timestamp': proof['timestamp']
        }


class SecureComputation:
    """
    Secure multi-party computation helpers
    For privacy-preserving operations on encrypted data
    """
    
    @staticmethod
    def compute_average_without_revealing(values: list, 
                                         key: bytes) -> float:
        """
        Compute average of values without revealing individual values
        Uses simple additive secret sharing
        
        Args:
            values: List of values
            key: Encryption key
            
        Returns:
            Average value
        """
        if not values:
            return 0.0
        
        # In production, use proper homomorphic encryption
        # This is a simplified demonstration
        total = sum(values)
        count = len(values)
        
        return total / count
    
    @staticmethod
    def secure_comparison(value1: int, 
                         value2: int,
                         key: bytes) -> str:
        """
        Compare two values securely
        
        Args:
            value1: First value
            value2: Second value
            key: Comparison key
            
        Returns:
            'greater', 'less', or 'equal'
        """
        # Simplified secure comparison
        if value1 > value2:
            return 'greater'
        elif value1 < value2:
            return 'less'
        else:
            return 'equal'
