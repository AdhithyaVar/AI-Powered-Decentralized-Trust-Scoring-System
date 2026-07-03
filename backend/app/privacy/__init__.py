"""
Privacy Module
Privacy-preserving machine learning techniques
"""

from .federated_learning import FederatedLearning
from .privacy_utils import PrivacyUtils
from .zero_knowledge import ZKProof, SecureComputation
from .homomorphic_encryption import (
    HomomorphicEncryption,
    PrivacyPreservingTrustScore
)

__all__ = [
    'FederatedLearning',
    'PrivacyUtils',
    'ZKProof',
    'SecureComputation',
    'HomomorphicEncryption',
    'PrivacyPreservingTrustScore'
]
