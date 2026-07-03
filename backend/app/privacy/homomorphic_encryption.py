"""
Homomorphic Encryption
Computation on encrypted data using TenSEAL
"""

import tenseal as ts
import numpy as np
from typing import List, Union, Optional
import pickle
import base64


class HomomorphicEncryption:
    """
    Homomorphic encryption for privacy-preserving ML computations
    Uses CKKS scheme for approximate arithmetic on encrypted data
    """
    
    def __init__(self, 
                 poly_modulus_degree: int = 8192,
                 coeff_mod_bit_sizes: List[int] = [60, 40, 40, 60],
                 scale: float = 2**40):
        """
        Initialize homomorphic encryption context
        
        Args:
            poly_modulus_degree: Polynomial modulus degree
            coeff_mod_bit_sizes: Coefficient modulus bit sizes
            scale: Scale for encoding
        """
        # Create TenSEAL context
        self.context = ts.context(
            ts.SCHEME_TYPE.CKKS,
            poly_modulus_degree=poly_modulus_degree,
            coeff_mod_bit_sizes=coeff_mod_bit_sizes
        )
        
        # Set scale
        self.context.global_scale = scale
        
        # Generate galois keys for rotations
        self.context.generate_galois_keys()
        
        print("✅ Homomorphic Encryption context initialized")
        print(f"   Polynomial degree: {poly_modulus_degree}")
        print(f"   Security level: ~128 bits")
    
    def encrypt_value(self, value: float) -> bytes:
        """
        Encrypt a single value
        
        Args:
            value: Value to encrypt
            
        Returns:
            Encrypted value (serialized)
        """
        encrypted = ts.ckks_vector(self.context, [value])
        return encrypted.serialize()
    
    def encrypt_vector(self, values: List[float]) -> bytes:
        """
        Encrypt a vector of values
        
        Args:
            values: List of values to encrypt
            
        Returns:
            Encrypted vector (serialized)
        """
        encrypted = ts.ckks_vector(self.context, values)
        return encrypted.serialize()
    
    def decrypt_value(self, encrypted_data: bytes) -> float:
        """
        Decrypt a single value
        
        Args:
            encrypted_data: Encrypted data
            
        Returns:
            Decrypted value
        """
        encrypted_vector = ts.lazy_ckks_vector_from(encrypted_data)
        encrypted_vector.link_context(self.context)
        decrypted = encrypted_vector.decrypt()
        return decrypted[0]
    
    def decrypt_vector(self, encrypted_data: bytes) -> List[float]:
        """
        Decrypt a vector
        
        Args:
            encrypted_data: Encrypted data
            
        Returns:
            Decrypted values
        """
        encrypted_vector = ts.lazy_ckks_vector_from(encrypted_data)
        encrypted_vector.link_context(self.context)
        return encrypted_vector.decrypt()
    
    def add_encrypted(self, 
                     encrypted1: bytes,
                     encrypted2: bytes) -> bytes:
        """
        Add two encrypted values
        
        Args:
            encrypted1: First encrypted value
            encrypted2: Second encrypted value
            
        Returns:
            Encrypted sum
        """
        vec1 = ts.lazy_ckks_vector_from(encrypted1)
        vec1.link_context(self.context)
        
        vec2 = ts.lazy_ckks_vector_from(encrypted2)
        vec2.link_context(self.context)
        
        result = vec1 + vec2
        return result.serialize()
    
    def multiply_encrypted(self,
                          encrypted1: bytes,
                          encrypted2: bytes) -> bytes:
        """
        Multiply two encrypted values
        
        Args:
            encrypted1: First encrypted value
            encrypted2: Second encrypted value
            
        Returns:
            Encrypted product
        """
        vec1 = ts.lazy_ckks_vector_from(encrypted1)
        vec1.link_context(self.context)
        
        vec2 = ts.lazy_ckks_vector_from(encrypted2)
        vec2.link_context(self.context)
        
        result = vec1 * vec2
        return result.serialize()
    
    def scalar_multiply(self,
                       encrypted: bytes,
                       scalar: float) -> bytes:
        """
        Multiply encrypted value by plaintext scalar
        
        Args:
            encrypted: Encrypted value
            scalar: Plaintext scalar
            
        Returns:
            Encrypted result
        """
        vec = ts.lazy_ckks_vector_from(encrypted)
        vec.link_context(self.context)
        
        result = vec * scalar
        return result.serialize()
    
    def compute_mean_encrypted(self, 
                              encrypted_values: List[bytes]) -> bytes:
        """
        Compute mean of encrypted values without decryption
        
        Args:
            encrypted_values: List of encrypted values
            
        Returns:
            Encrypted mean
        """
        if not encrypted_values:
            raise ValueError("Empty list of encrypted values")
        
        # Start with first value
        result_vec = ts.lazy_ckks_vector_from(encrypted_values[0])
        result_vec.link_context(self.context)
        
        # Add remaining values
        for encrypted in encrypted_values[1:]:
            vec = ts.lazy_ckks_vector_from(encrypted)
            vec.link_context(self.context)
            result_vec = result_vec + vec
        
        # Divide by count
        count = len(encrypted_values)
        result_vec = result_vec * (1.0 / count)
        
        return result_vec.serialize()
    
    def compute_weighted_sum_encrypted(self,
                                      encrypted_values: List[bytes],
                                      weights: List[float]) -> bytes:
        """
        Compute weighted sum of encrypted values
        
        Args:
            encrypted_values: List of encrypted values
            weights: List of weights
            
        Returns:
            Encrypted weighted sum
        """
        if len(encrypted_values) != len(weights):
            raise ValueError("Mismatched lengths")
        
        if not encrypted_values:
            raise ValueError("Empty list")
        
        # Start with first weighted value
        first_vec = ts.lazy_ckks_vector_from(encrypted_values[0])
        first_vec.link_context(self.context)
        result_vec = first_vec * weights[0]
        
        # Add remaining weighted values
        for encrypted, weight in zip(encrypted_values[1:], weights[1:]):
            vec = ts.lazy_ckks_vector_from(encrypted)
            vec.link_context(self.context)
            weighted = vec * weight
            result_vec = result_vec + weighted
        
        return result_vec.serialize()
    
    def polynomial_evaluation_encrypted(self,
                                       encrypted_x: bytes,
                                       coefficients: List[float]) -> bytes:
        """
        Evaluate polynomial on encrypted value
        P(x) = c0 + c1*x + c2*x^2 + ...
        
        Args:
            encrypted_x: Encrypted input
            coefficients: Polynomial coefficients [c0, c1, c2, ...]
            
        Returns:
            Encrypted result P(encrypted_x)
        """
        x_vec = ts.lazy_ckks_vector_from(encrypted_x)
        x_vec.link_context(self.context)
        
        # Start with constant term
        result = ts.ckks_vector(self.context, [coefficients[0]])
        
        # Current power of x
        x_power = x_vec
        
        # Add polynomial terms
        for coef in coefficients[1:]:
            term = x_power * coef
            result = result + term
            x_power = x_power * x_vec  # Next power
        
        return result.serialize()
    
    def export_context(self) -> bytes:
        """
        Export context for sharing (without secret key)
        
        Returns:
            Serialized public context
        """
        # Make context public (remove secret key)
        self.context.make_context_public()
        return self.context.serialize()
    
    def import_context(self, context_data: bytes):
        """
        Import context
        
        Args:
            context_data: Serialized context
        """
        self.context = ts.context_from(context_data)
        print("✅ Context imported")
    
    def get_security_level(self) -> int:
        """
        Get estimated security level in bits
        
        Returns:
            Security level
        """
        # CKKS with poly_modulus_degree=8192 provides ~128-bit security
        return 128


class PrivacyPreservingTrustScore:
    """
    Privacy-preserving trust score computation
    Combines homomorphic encryption with secure aggregation
    """
    
    def __init__(self):
        """Initialize privacy-preserving trust scorer"""
        self.he = HomomorphicEncryption()
    
    def encrypt_user_data(self, 
                         trust_features: List[float]) -> Dict[str, bytes]:
        """
        Encrypt user trust features
        
        Args:
            trust_features: List of features (completion rate, quality, etc.)
            
        Returns:
            Dictionary of encrypted features
        """
        return {
            'encrypted_features': self.he.encrypt_vector(trust_features),
            'feature_count': len(trust_features)
        }
    
    def compute_trust_score_encrypted(self,
                                     encrypted_features: bytes,
                                     model_weights: List[float]) -> bytes:
        """
        Compute trust score on encrypted features
        
        Args:
            encrypted_features: Encrypted feature vector
            model_weights: Model weights (plaintext)
            
        Returns:
            Encrypted trust score
        """
        # Compute weighted sum: score = w1*f1 + w2*f2 + ...
        return self.he.compute_weighted_sum_encrypted(
            [encrypted_features] * len(model_weights),
            model_weights
        )
    
    def aggregate_encrypted_scores(self,
                                   encrypted_scores: List[bytes]) -> bytes:
        """
        Aggregate multiple encrypted trust scores
        
        Args:
            encrypted_scores: List of encrypted scores
            
        Returns:
            Encrypted average score
        """
        return self.he.compute_mean_encrypted(encrypted_scores)
    
    def verify_threshold_encrypted(self,
                                  encrypted_score: bytes,
                                  threshold: float) -> bool:
        """
        Verify if encrypted score meets threshold
        (Note: This requires some interaction or partial decryption)
        
        Args:
            encrypted_score: Encrypted trust score
            threshold: Minimum threshold
            
        Returns:
            True if meets threshold
        """
        # In practice, this would use secure comparison protocols
        # For demo, we decrypt and compare
        score = self.he.decrypt_value(encrypted_score)
        return score >= threshold
