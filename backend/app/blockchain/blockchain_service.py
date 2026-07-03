"""
Blockchain Service
Integrates blockchain with the trust scoring system
"""

import os
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from datetime import datetime

from .blockchain import Blockchain
from ..models.trust_score import TrustScore


class BlockchainService:
    """
    Service for managing blockchain operations
    """
    
    def __init__(self, db: Session, blockchain_file: Optional[str] = None):
        """
        Initialize blockchain service
        
        Args:
            db: Database session
            blockchain_file: Path to blockchain storage file
        """
        self.db = db
        self.blockchain_file = blockchain_file or os.path.join(
            os.path.dirname(__file__), '..', '..', 'blockchain_data', 'trust_chain.json'
        )
        
        # Load or create blockchain
        self.blockchain = self._load_or_create_blockchain()
        
        # Save new blockchain if file doesn't exist
        if not os.path.exists(self.blockchain_file):
            self._save_blockchain()
    
    def _load_or_create_blockchain(self) -> Blockchain:
        """Load existing blockchain or create new one"""
        if os.path.exists(self.blockchain_file):
            try:
                blockchain = Blockchain.load_from_file(self.blockchain_file)
                print(f"✅ Blockchain loaded: {len(blockchain)} blocks")
                return blockchain
            except Exception as e:
                print(f"⚠️  Error loading blockchain: {e}")
                print("   Creating new blockchain...")
        
        # Create new blockchain
        blockchain = Blockchain(difficulty=2)
        # Save will be done after self.blockchain is assigned in __init__
        print(f"✅ New blockchain created")
        return blockchain
    
    def _save_blockchain(self):
        """Save blockchain to file"""
        try:
            self.blockchain.save_to_file(self.blockchain_file)
        except Exception as e:
            print(f"❌ Error saving blockchain: {e}")
    
    def store_trust_score(
        self,
        trust_score_id: int,
        auto_save: bool = True
    ) -> Optional[Dict[str, Any]]:
        """
        Store a trust score on the blockchain
        
        Args:
            trust_score_id: Database ID of trust score
            auto_save: Whether to auto-save blockchain
            
        Returns:
            Block data or None if error
        """
        # Get trust score from database
        trust_score = self.db.query(TrustScore).filter(
            TrustScore.id == trust_score_id
        ).first()
        
        if not trust_score:
            print(f"❌ Trust score {trust_score_id} not found")
            return None
        
        # Add to blockchain
        try:
            block = self.blockchain.add_trust_score(
                user_id=trust_score.user_id,
                trust_score=trust_score.trust_score,
                score_id=trust_score.id,
                metadata={
                    "confidence": trust_score.confidence,
                    "category": trust_score.score_category,
                    "model_version": trust_score.model_version,
                    "fraud_risk": trust_score.fraud_risk_level
                }
            )
            
            # Update database with blockchain hash
            trust_score.blockchain_hash = block.hash
            trust_score.blockchain_verified = True
            self.db.commit()
            
            # Save blockchain
            if auto_save:
                self._save_blockchain()
            
            print(f"✅ Trust score {trust_score_id} stored on blockchain")
            print(f"   Block: {block.index}, Hash: {block.hash[:16]}...")
            
            return {
                "block_index": block.index,
                "block_hash": block.hash,
                "trust_score": trust_score.trust_score,
                "user_id": trust_score.user_id,
                "timestamp": block.timestamp
            }
            
        except Exception as e:
            print(f"❌ Error storing on blockchain: {e}")
            return None
    
    def verify_trust_score(
        self,
        trust_score_id: int
    ) -> Dict[str, Any]:
        """
        Verify a trust score against blockchain
        
        Args:
            trust_score_id: Database ID of trust score
            
        Returns:
            Verification result
        """
        # Get trust score from database
        trust_score = self.db.query(TrustScore).filter(
            TrustScore.id == trust_score_id
        ).first()
        
        if not trust_score:
            return {
                "verified": False,
                "message": "Trust score not found in database"
            }
        
        if not trust_score.blockchain_hash:
            return {
                "verified": False,
                "message": "Trust score not stored on blockchain"
            }
        
        # Get block from blockchain
        block = self.blockchain.get_block_by_hash(trust_score.blockchain_hash)
        
        if not block:
            return {
                "verified": False,
                "message": "Block not found on blockchain"
            }
        
        # Verify data matches
        if (block.data.get("user_id") == trust_score.user_id and
            block.data.get("score_id") == trust_score.id and
            block.data.get("trust_score") == trust_score.trust_score):
            
            return {
                "verified": True,
                "message": "Trust score verified on blockchain",
                "block_index": block.index,
                "block_hash": block.hash,
                "immutable": True
            }
        
        return {
            "verified": False,
            "message": "Data mismatch between database and blockchain"
        }
    
    def get_user_blockchain_history(
        self,
        user_id: int
    ) -> List[Dict[str, Any]]:
        """
        Get user's trust score history from blockchain
        
        Args:
            user_id: User ID
            
        Returns:
            List of trust score history
        """
        return self.blockchain.get_trust_score_history(user_id)
    
    def get_blockchain_stats(self) -> Dict[str, Any]:
        """Get blockchain statistics"""
        return self.blockchain.get_chain_stats()
    
    def get_latest_blocks(self, count: int = 10) -> List[Dict[str, Any]]:
        """
        Get latest blocks from blockchain
        
        Args:
            count: Number of blocks to retrieve
            
        Returns:
            List of block data
        """
        blocks = []
        start_index = max(0, len(self.blockchain) - count)
        
        for i in range(start_index, len(self.blockchain)):
            block = self.blockchain.get_block_by_index(i)
            if block:
                blocks.append(block.to_dict())
        
        return blocks
    
    def validate_blockchain(self) -> Dict[str, Any]:
        """
        Validate entire blockchain integrity
        
        Returns:
            Validation result
        """
        is_valid = self.blockchain.is_valid()
        
        return {
            "valid": is_valid,
            "total_blocks": len(self.blockchain),
            "message": "Blockchain is valid" if is_valid else "Blockchain integrity compromised"
        }


if __name__ == "__main__":
    print("="*60)
    print("   Blockchain Service Test")
    print("="*60 + "\n")
    
    # Note: This test requires database connection
    # Run from main app context
    
    print("✅ Blockchain service module ready")
    print("\nTo use:")
    print("  from app.blockchain.blockchain_service import BlockchainService")
    print("  service = BlockchainService(db)")
    print("  service.store_trust_score(score_id)")
