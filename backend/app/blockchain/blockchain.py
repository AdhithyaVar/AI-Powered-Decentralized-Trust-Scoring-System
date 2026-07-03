"""
Blockchain Class
Main blockchain implementation for trust score storage
"""

import json
import os
from datetime import datetime
from typing import List, Dict, Any, Optional
from .block import Block, GenesisBlock


class Blockchain:
    """
    Custom blockchain for storing trust scores immutably
    """
    
    def __init__(self, difficulty: int = 2):
        """
        Initialize blockchain
        
        Args:
            difficulty: Mining difficulty (number of leading zeros)
        """
        self.chain: List[Block] = []
        self.difficulty = difficulty
        self.pending_transactions: List[Dict[str, Any]] = []
        
        # Create genesis block
        self.chain.append(GenesisBlock())
    
    def get_latest_block(self) -> Block:
        """Get the most recent block"""
        return self.chain[-1]
    
    def add_block(self, data: Dict[str, Any]) -> Block:
        """
        Add a new block to the chain
        
        Args:
            data: Block data to store
            
        Returns:
            Newly created block
        """
        new_block = Block(
            index=len(self.chain),
            timestamp=datetime.utcnow().isoformat(),
            data=data,
            previous_hash=self.get_latest_block().hash
        )
        
        # Mine the block
        new_block.mine_block(self.difficulty)
        
        # Add to chain
        self.chain.append(new_block)
        
        return new_block
    
    def add_trust_score(
        self,
        user_id: int,
        trust_score: float,
        score_id: int,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Block:
        """
        Add a trust score to the blockchain
        
        Args:
            user_id: User ID
            trust_score: Trust score value
            score_id: Database score ID
            metadata: Additional metadata
            
        Returns:
            Block containing the trust score
        """
        data = {
            "type": "trust_score",
            "user_id": user_id,
            "trust_score": trust_score,
            "score_id": score_id,
            "timestamp": datetime.utcnow().isoformat(),
            "metadata": metadata or {}
        }
        
        return self.add_block(data)
    
    def add_transaction(self, transaction_data: Dict[str, Any]) -> Block:
        """
        Add a general transaction to blockchain
        
        Args:
            transaction_data: Transaction data
            
        Returns:
            Block containing the transaction
        """
        return self.add_block(transaction_data)
    
    def is_valid(self) -> bool:
        """
        Validate the entire blockchain
        
        Returns:
            True if valid, False otherwise
        """
        for i in range(1, len(self.chain)):
            current_block = self.chain[i]
            previous_block = self.chain[i - 1]
            
            # Check if current block hash is correct
            if current_block.hash != current_block.calculate_hash():
                print(f"❌ Block {i} has invalid hash")
                return False
            
            # Check if previous hash matches
            if current_block.previous_hash != previous_block.hash:
                print(f"❌ Block {i} has invalid previous hash")
                return False
        
        return True
    
    def get_block_by_index(self, index: int) -> Optional[Block]:
        """Get block by index"""
        if 0 <= index < len(self.chain):
            return self.chain[index]
        return None
    
    def get_block_by_hash(self, block_hash: str) -> Optional[Block]:
        """Get block by hash"""
        for block in self.chain:
            if block.hash == block_hash:
                return block
        return None
    
    def get_blocks_by_user(self, user_id: int) -> List[Block]:
        """Get all blocks for a specific user"""
        user_blocks = []
        for block in self.chain:
            if isinstance(block.data, dict) and block.data.get("user_id") == user_id:
                user_blocks.append(block)
        return user_blocks
    
    def get_trust_score_history(self, user_id: int) -> List[Dict[str, Any]]:
        """
        Get trust score history for a user from blockchain
        
        Args:
            user_id: User ID
            
        Returns:
            List of trust scores with metadata
        """
        user_blocks = self.get_blocks_by_user(user_id)
        
        history = []
        for block in user_blocks:
            if block.data.get("type") == "trust_score":
                history.append({
                    "block_index": block.index,
                    "block_hash": block.hash,
                    "trust_score": block.data.get("trust_score"),
                    "timestamp": block.data.get("timestamp"),
                    "score_id": block.data.get("score_id"),
                    "metadata": block.data.get("metadata", {})
                })
        
        return history
    
    def verify_trust_score(
        self,
        user_id: int,
        trust_score: float,
        timestamp: str
    ) -> bool:
        """
        Verify if a trust score exists on blockchain
        
        Args:
            user_id: User ID
            trust_score: Trust score to verify
            timestamp: Timestamp of score
            
        Returns:
            True if verified, False otherwise
        """
        user_blocks = self.get_blocks_by_user(user_id)
        
        for block in user_blocks:
            if (block.data.get("trust_score") == trust_score and
                block.data.get("timestamp") == timestamp):
                return True
        
        return False
    
    def get_chain_stats(self) -> Dict[str, Any]:
        """Get blockchain statistics"""
        total_blocks = len(self.chain)
        total_trust_scores = sum(
            1 for block in self.chain
            if isinstance(block.data, dict) and block.data.get("type") == "trust_score"
        )
        
        return {
            "total_blocks": total_blocks,
            "total_trust_scores": total_trust_scores,
            "latest_block_hash": self.get_latest_block().hash,
            "is_valid": self.is_valid(),
            "difficulty": self.difficulty
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert blockchain to dictionary"""
        return {
            "chain": [block.to_dict() for block in self.chain],
            "difficulty": self.difficulty,
            "stats": self.get_chain_stats()
        }
    
    def save_to_file(self, filepath: str):
        """Save blockchain to JSON file"""
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        with open(filepath, 'w') as f:
            json.dump(self.to_dict(), f, indent=2)
        
        print(f"💾 Blockchain saved to: {filepath}")
    
    @classmethod
    def load_from_file(cls, filepath: str) -> 'Blockchain':
        """Load blockchain from JSON file"""
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        blockchain = cls(difficulty=data.get("difficulty", 2))
        blockchain.chain = [Block.from_dict(b) for b in data["chain"]]
        
        print(f"📂 Blockchain loaded from: {filepath}")
        return blockchain
    
    def __len__(self) -> int:
        return len(self.chain)
    
    def __repr__(self) -> str:
        return f"Blockchain(blocks={len(self.chain)}, valid={self.is_valid()})"


if __name__ == "__main__":
    print("="*60)
    print("   Custom Blockchain Test")
    print("="*60 + "\n")
    
    # Create blockchain
    print("1️⃣ Creating blockchain...")
    blockchain = Blockchain(difficulty=2)
    print(f"   {blockchain}\n")
    
    # Add trust scores
    print("2️⃣ Adding trust scores...")
    blockchain.add_trust_score(
        user_id=1,
        trust_score=87.5,
        score_id=1,
        metadata={"category": "Excellent"}
    )
    blockchain.add_trust_score(
        user_id=1,
        trust_score=88.2,
        score_id=2,
        metadata={"category": "Excellent"}
    )
    print(f"   Total blocks: {len(blockchain)}\n")
    
    # Validate chain
    print("3️⃣ Validating blockchain...")
    is_valid = blockchain.is_valid()
    print(f"   Valid: {is_valid}\n")
    
    # Get stats
    print("4️⃣ Blockchain statistics:")
    stats = blockchain.get_chain_stats()
    for key, value in stats.items():
        print(f"   {key}: {value}")
    
    # Get user history
    print("\n5️⃣ User trust score history:")
    history = blockchain.get_trust_score_history(user_id=1)
    for entry in history:
        print(f"   Block {entry['block_index']}: Score={entry['trust_score']}")
    
    print("\n✅ Blockchain test complete!")
