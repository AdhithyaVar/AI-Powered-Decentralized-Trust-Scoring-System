"""
Block Class
Represents a single block in the blockchain
"""

import hashlib
import json
from datetime import datetime
from typing import Any, Dict


class Block:
    """
    A block in the blockchain containing trust score data
    """
    
    def __init__(
        self,
        index: int,
        timestamp: str,
        data: Dict[str, Any],
        previous_hash: str,
        nonce: int = 0
    ):
        """
        Initialize a block
        
        Args:
            index: Block position in chain
            timestamp: When block was created
            data: Block data (trust scores, transactions)
            previous_hash: Hash of previous block
            nonce: Proof of work nonce
        """
        self.index = index
        self.timestamp = timestamp
        self.data = data
        self.previous_hash = previous_hash
        self.nonce = nonce
        self.hash = self.calculate_hash()
    
    def calculate_hash(self) -> str:
        """
        Calculate SHA-256 hash of block
        
        Returns:
            Block hash as hex string
        """
        block_string = json.dumps({
            "index": self.index,
            "timestamp": self.timestamp,
            "data": self.data,
            "previous_hash": self.previous_hash,
            "nonce": self.nonce
        }, sort_keys=True)
        
        return hashlib.sha256(block_string.encode()).hexdigest()
    
    def mine_block(self, difficulty: int = 2):
        """
        Mine block using Proof of Work
        
        Args:
            difficulty: Number of leading zeros required
        """
        target = "0" * difficulty
        
        while not self.hash.startswith(target):
            self.nonce += 1
            self.hash = self.calculate_hash()
        
        print(f"⛏️  Block mined: {self.hash}")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert block to dictionary"""
        return {
            "index": self.index,
            "timestamp": self.timestamp,
            "data": self.data,
            "previous_hash": self.previous_hash,
            "nonce": self.nonce,
            "hash": self.hash
        }
    
    @classmethod
    def from_dict(cls, block_dict: Dict[str, Any]) -> 'Block':
        """Create block from dictionary"""
        block = cls(
            index=block_dict["index"],
            timestamp=block_dict["timestamp"],
            data=block_dict["data"],
            previous_hash=block_dict["previous_hash"],
            nonce=block_dict["nonce"]
        )
        block.hash = block_dict["hash"]
        return block
    
    def __repr__(self) -> str:
        return f"Block(index={self.index}, hash={self.hash[:10]}...)"


class GenesisBlock(Block):
    """
    First block in the blockchain
    """
    
    def __init__(self):
        """Create genesis block"""
        super().__init__(
            index=0,
            timestamp=datetime.utcnow().isoformat(),
            data={
                "message": "Trust Scoring System - Genesis Block",
                "created_by": "Udhaya Adhithya Varman & Dhanush S",
                "purpose": "Decentralized Trust Evaluation Platform",
                "version": "1.0"
            },
            previous_hash="0",
            nonce=0
        )
        # Mine genesis block
        self.mine_block(difficulty=2)


if __name__ == "__main__":
    # Test block creation
    print("Creating Genesis Block...")
    genesis = GenesisBlock()
    print(f"Genesis Block: {genesis}")
    print(f"Hash: {genesis.hash}")
    print(f"Data: {genesis.data}")
    
    # Create second block
    print("\nCreating Block 1...")
    block1 = Block(
        index=1,
        timestamp=datetime.utcnow().isoformat(),
        data={"trust_score": 85.5, "user_id": 1},
        previous_hash=genesis.hash
    )
    block1.mine_block(difficulty=2)
    print(f"Block 1: {block1}")
    print(f"Hash: {block1.hash}")
