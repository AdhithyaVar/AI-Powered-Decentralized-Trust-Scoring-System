"""
Storage Manager
High-level interface for trust score data storage on IPFS
"""

from typing import Dict, Any, Optional
from datetime import datetime
import json
from sqlalchemy.orm import Session

from .ipfs_client import IPFSClient
from ..models.trust_score import TrustScore


class StorageManager:
    """
    Manages storage of trust scores and related data on IPFS
    Provides caching and verification
    """
    
    def __init__(self, 
                 db: Session,
                 ipfs_client: Optional[IPFSClient] = None):
        """
        Initialize storage manager
        
        Args:
            db: Database session
            ipfs_client: IPFS client instance
        """
        self.db = db
        self.ipfs = ipfs_client or IPFSClient()
        self.cache = {}  # Simple in-memory cache
    
    def store_trust_score_data(self, 
                               trust_score_id: int,
                               additional_data: Dict[str, Any]) -> Dict[str, str]:
        """
        Store trust score additional data on IPFS
        
        Args:
            trust_score_id: Trust score ID
            additional_data: Additional metadata to store
            
        Returns:
            Dictionary with IPFS hash and metadata
        """
        # Get trust score from database
        trust_score = self.db.query(TrustScore).filter(
            TrustScore.id == trust_score_id
        ).first()
        
        if not trust_score:
            raise ValueError(f"Trust score {trust_score_id} not found")
        
        # Prepare data package
        data_package = {
            'trust_score_id': trust_score_id,
            'user_id': trust_score.user_id,
            'score': float(trust_score.score),
            'confidence': float(trust_score.confidence),
            'factors': trust_score.factors or {},
            'timestamp': trust_score.calculated_at.isoformat(),
            'additional_data': additional_data,
            'version': '1.0'
        }
        
        # Upload to IPFS
        result = self.ipfs.add_json(data_package)
        
        # Pin the content
        self.ipfs.pin(result['hash'])
        
        # Cache locally
        self.cache[result['hash']] = data_package
        
        return {
            'ipfs_hash': result['hash'],
            'size': result['size'],
            'trust_score_id': trust_score_id
        }
    
    def retrieve_trust_score_data(self, ipfs_hash: str) -> Dict[str, Any]:
        """
        Retrieve trust score data from IPFS
        
        Args:
            ipfs_hash: IPFS content hash
            
        Returns:
            Trust score data package
        """
        # Check cache first
        if ipfs_hash in self.cache:
            return self.cache[ipfs_hash]
        
        # Retrieve from IPFS
        data = self.ipfs.get_json(ipfs_hash)
        
        # Validate data structure
        required_fields = ['trust_score_id', 'user_id', 'score', 'timestamp']
        if not all(field in data for field in required_fields):
            raise ValueError("Invalid trust score data structure")
        
        # Cache for future use
        self.cache[ipfs_hash] = data
        
        return data
    
    def store_project_evidence(self,
                              project_id: int,
                              evidence_type: str,
                              evidence_data: Dict[str, Any]) -> Dict[str, str]:
        """
        Store project evidence on IPFS
        
        Args:
            project_id: Project ID
            evidence_type: Type of evidence (completion, quality, communication)
            evidence_data: Evidence details
            
        Returns:
            Dictionary with IPFS hash
        """
        evidence_package = {
            'project_id': project_id,
            'evidence_type': evidence_type,
            'evidence_data': evidence_data,
            'timestamp': datetime.utcnow().isoformat(),
            'version': '1.0'
        }
        
        result = self.ipfs.add_json(evidence_package)
        self.ipfs.pin(result['hash'])
        
        return {
            'ipfs_hash': result['hash'],
            'evidence_type': evidence_type,
            'project_id': project_id
        }
    
    def store_dispute_evidence(self,
                              dispute_id: int,
                              submitter: str,
                              evidence: Dict[str, Any]) -> Dict[str, str]:
        """
        Store dispute evidence on IPFS
        
        Args:
            dispute_id: Dispute ID
            submitter: Who submitted the evidence
            evidence: Evidence data
            
        Returns:
            Dictionary with IPFS hash
        """
        evidence_package = {
            'dispute_id': dispute_id,
            'submitter': submitter,
            'evidence': evidence,
            'timestamp': datetime.utcnow().isoformat(),
            'version': '1.0'
        }
        
        result = self.ipfs.add_json(evidence_package)
        self.ipfs.pin(result['hash'])
        
        return {
            'ipfs_hash': result['hash'],
            'dispute_id': dispute_id
        }
    
    def verify_integrity(self, 
                        ipfs_hash: str,
                        expected_data: Dict[str, Any]) -> bool:
        """
        Verify data integrity by comparing with expected data
        
        Args:
            ipfs_hash: IPFS content hash
            expected_data: Expected data for comparison
            
        Returns:
            True if data matches, False otherwise
        """
        try:
            stored_data = self.retrieve_trust_score_data(ipfs_hash)
            
            # Compare key fields
            keys_to_check = ['trust_score_id', 'user_id', 'score']
            
            for key in keys_to_check:
                if key in expected_data:
                    if stored_data.get(key) != expected_data.get(key):
                        return False
            
            return True
        except Exception as e:
            print(f"⚠️  Integrity verification failed: {e}")
            return False
    
    def get_storage_stats(self) -> Dict[str, Any]:
        """
        Get storage statistics
        
        Returns:
            Storage stats including IPFS and cache info
        """
        ipfs_stats = self.ipfs.get_stats()
        
        return {
            'ipfs': ipfs_stats,
            'cache_size': len(self.cache),
            'cached_items': list(self.cache.keys())
        }
    
    def clear_cache(self):
        """Clear the local cache"""
        self.cache.clear()
        print("🧹 Storage cache cleared")
    
    def batch_store(self, 
                    items: list,
                    item_type: str = 'trust_score') -> list:
        """
        Store multiple items in batch
        
        Args:
            items: List of items to store
            item_type: Type of items
            
        Returns:
            List of IPFS hashes
        """
        results = []
        
        for item in items:
            try:
                if item_type == 'trust_score':
                    result = self.store_trust_score_data(
                        item['trust_score_id'],
                        item.get('additional_data', {})
                    )
                elif item_type == 'evidence':
                    result = self.store_project_evidence(
                        item['project_id'],
                        item['evidence_type'],
                        item['evidence_data']
                    )
                else:
                    result = self.ipfs.add_json(item)
                
                results.append(result)
            except Exception as e:
                print(f"⚠️  Failed to store item: {e}")
                results.append({'error': str(e)})
        
        return results
