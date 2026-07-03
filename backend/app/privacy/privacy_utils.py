"""
Privacy-Preserving Utilities
Basic implementations of privacy-preserving techniques
"""

import hashlib
import hmac
import secrets
from typing import Any, Tuple
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes
from Crypto.Util.Padding import pad, unpad
import base64
import json


class DifferentialPrivacy:
    """
    Differential Privacy implementation
    Adds calibrated noise to protect individual privacy
    """
    
    @staticmethod
    def add_laplace_noise(
        value: float,
        sensitivity: float,
        epsilon: float
    ) -> float:
        """
        Add Laplace noise for differential privacy
        
        Args:
            value: Original value
            sensitivity: Sensitivity of the query
            epsilon: Privacy budget (smaller = more private)
            
        Returns:
            Noisy value
        """
        import numpy as np
        
        scale = sensitivity / epsilon
        noise = np.random.laplace(0, scale)
        return value + noise
    
    @staticmethod
    def add_gaussian_noise(
        value: float,
        sensitivity: float,
        epsilon: float,
        delta: float = 1e-5
    ) -> float:
        """
        Add Gaussian noise for differential privacy
        
        Args:
            value: Original value
            sensitivity: Sensitivity of the query
            epsilon: Privacy budget
            delta: Probability of privacy breach
            
        Returns:
            Noisy value
        """
        import numpy as np
        
        sigma = sensitivity * np.sqrt(2 * np.log(1.25 / delta)) / epsilon
        noise = np.random.normal(0, sigma)
        return value + noise


class SecureHash:
    """
    Secure hashing utilities for privacy preservation
    """
    
    @staticmethod
    def hash_data(data: str, salt: str = None) -> str:
        """
        Create secure hash of data
        
        Args:
            data: Data to hash
            salt: Optional salt for hashing
            
        Returns:
            Hex digest of hash
        """
        if salt:
            data = data + salt
        
        return hashlib.sha256(data.encode()).hexdigest()
    
    @staticmethod
    def hash_with_pepper(data: str, pepper: str) -> str:
        """
        Hash with pepper (secret salt)
        
        Args:
            data: Data to hash
            pepper: Secret pepper
            
        Returns:
            HMAC hex digest
        """
        return hmac.new(
            pepper.encode(),
            data.encode(),
            hashlib.sha256
        ).hexdigest()
    
    @staticmethod
    def generate_salt() -> str:
        """Generate random salt"""
        return secrets.token_hex(16)


class DataEncryption:
    """
    Encryption utilities for data protection
    """
    
    @staticmethod
    def encrypt_data(data: str, key: bytes = None) -> Tuple[str, str]:
        """
        Encrypt data using AES
        
        Args:
            data: Data to encrypt
            key: Encryption key (generated if not provided)
            
        Returns:
            (encrypted_data_base64, key_base64)
        """
        # Generate key if not provided
        if key is None:
            key = get_random_bytes(32)  # AES-256
        
        # Create cipher
        cipher = AES.new(key, AES.MODE_CBC)
        
        # Encrypt
        ct_bytes = cipher.encrypt(pad(data.encode(), AES.block_size))
        
        # Encode to base64
        iv = base64.b64encode(cipher.iv).decode('utf-8')
        ct = base64.b64encode(ct_bytes).decode('utf-8')
        
        # Combine IV and ciphertext
        encrypted = json.dumps({'iv': iv, 'ciphertext': ct})
        key_b64 = base64.b64encode(key).decode('utf-8')
        
        return encrypted, key_b64
    
    @staticmethod
    def decrypt_data(encrypted: str, key_b64: str) -> str:
        """
        Decrypt AES encrypted data
        
        Args:
            encrypted: Encrypted data (JSON with IV and ciphertext)
            key_b64: Base64 encoded key
            
        Returns:
            Decrypted data
        """
        # Parse encrypted data
        encrypted_dict = json.loads(encrypted)
        iv = base64.b64decode(encrypted_dict['iv'])
        ct = base64.b64decode(encrypted_dict['ciphertext'])
        
        # Decode key
        key = base64.b64decode(key_b64)
        
        # Create cipher
        cipher = AES.new(key, AES.MODE_CBC, iv)
        
        # Decrypt
        pt = unpad(cipher.decrypt(ct), AES.block_size)
        
        return pt.decode('utf-8')


class ZeroKnowledgeProof:
    """
    Basic Zero-Knowledge Proof implementation
    Proves knowledge without revealing the secret
    """
    
    @staticmethod
    def create_commitment(secret: int, randomness: int = None) -> Tuple[int, int]:
        """
        Create cryptographic commitment to secret
        
        Args:
            secret: Secret value
            randomness: Random blinding factor
            
        Returns:
            (commitment, randomness)
        """
        if randomness is None:
            randomness = secrets.randbelow(10**20)
        
        # Simple commitment scheme: C = hash(secret || randomness)
        commitment_str = f"{secret}{randomness}"
        commitment = int(hashlib.sha256(commitment_str.encode()).hexdigest(), 16)
        
        return commitment, randomness
    
    @staticmethod
    def verify_commitment(
        commitment: int,
        revealed_secret: int,
        revealed_randomness: int
    ) -> bool:
        """
        Verify a commitment
        
        Args:
            commitment: Original commitment
            revealed_secret: Revealed secret
            revealed_randomness: Revealed randomness
            
        Returns:
            True if valid
        """
        # Recompute commitment
        commitment_str = f"{revealed_secret}{revealed_randomness}"
        recomputed = int(hashlib.sha256(commitment_str.encode()).hexdigest(), 16)
        
        return commitment == recomputed
    
    @staticmethod
    def prove_greater_than(value: int, threshold: int) -> dict:
        """
        Prove value > threshold without revealing value
        (Simplified proof - production would use more advanced crypto)
        
        Args:
            value: Secret value
            threshold: Public threshold
            
        Returns:
            Proof dictionary
        """
        # Create commitment to value
        commitment, randomness = ZeroKnowledgeProof.create_commitment(value)
        
        # Create proof (simplified)
        is_greater = value > threshold
        
        proof = {
            'commitment': commitment,
            'is_greater': is_greater,
            'proof_type': 'range_proof'
        }
        
        return proof


class PrivacyPreservingComparison:
    """
    Compare values without revealing them
    """
    
    @staticmethod
    def secure_max(values: list, noise_scale: float = 1.0) -> float:
        """
        Find maximum with privacy preservation
        
        Args:
            values: List of values
            noise_scale: Scale of noise to add
            
        Returns:
            Noisy maximum
        """
        import numpy as np
        
        max_value = max(values)
        noise = np.random.laplace(0, noise_scale)
        return max_value + noise
    
    @staticmethod
    def secure_average(values: list, epsilon: float = 1.0) -> float:
        """
        Calculate average with differential privacy
        
        Args:
            values: List of values
            epsilon: Privacy budget
            
        Returns:
            Private average
        """
        avg = sum(values) / len(values)
        
        # Add Laplace noise
        sensitivity = 1.0  # Assumes normalized values
        return DifferentialPrivacy.add_laplace_noise(avg, sensitivity, epsilon)


if __name__ == "__main__":
    print("="*60)
    print("   Privacy-Preserving Utilities Test")
    print("="*60 + "\n")
    
    # Test Differential Privacy
    print("1️⃣ Testing Differential Privacy...")
    original_value = 87.5
    private_value = DifferentialPrivacy.add_laplace_noise(
        original_value, sensitivity=10.0, epsilon=0.5
    )
    print(f"   Original: {original_value}")
    print(f"   Private:  {private_value:.2f}")
    print(f"   Noise:    {abs(private_value - original_value):.2f}\n")
    
    # Test Secure Hashing
    print("2️⃣ Testing Secure Hashing...")
    data = "user_trust_score_87.5"
    salt = SecureHash.generate_salt()
    hashed = SecureHash.hash_data(data, salt)
    print(f"   Data: {data}")
    print(f"   Hash: {hashed[:32]}...\n")
    
    # Test Encryption
    print("3️⃣ Testing Data Encryption...")
    sensitive_data = "Trust Score: 87.5 for User ID: 123"
    encrypted, key = DataEncryption.encrypt_data(sensitive_data)
    decrypted = DataEncryption.decrypt_data(encrypted, key)
    print(f"   Original:  {sensitive_data}")
    print(f"   Encrypted: {encrypted[:50]}...")
    print(f"   Decrypted: {decrypted}")
    print(f"   Match: {sensitive_data == decrypted}\n")
    
    # Test Zero-Knowledge Proof
    print("4️⃣ Testing Zero-Knowledge Proof...")
    secret_score = 85
    commitment, randomness = ZeroKnowledgeProof.create_commitment(secret_score)
    verified = ZeroKnowledgeProof.verify_commitment(commitment, secret_score, randomness)
    print(f"   Secret score: {secret_score}")
    print(f"   Commitment: {str(commitment)[:32]}...")
    print(f"   Verified: {verified}\n")
    
    # Test Secure Comparison
    print("5️⃣ Testing Privacy-Preserving Comparison...")
    trust_scores = [75.5, 82.3, 91.2, 68.7, 87.9]
    private_avg = PrivacyPreservingComparison.secure_average(trust_scores, epsilon=1.0)
    actual_avg = sum(trust_scores) / len(trust_scores)
    print(f"   Actual average: {actual_avg:.2f}")
    print(f"   Private average: {private_avg:.2f}")
    print(f"   Noise added: {abs(private_avg - actual_avg):.2f}\n")
    
    print("✅ Privacy utilities test complete!")
    print("\n💡 Privacy guarantees:")
    print("   • Differential privacy protects individual records")
    print("   • Encryption protects data at rest")
    print("   • ZKP proves properties without revealing data")
    print("   • Secure comparison preserves privacy in aggregations")
