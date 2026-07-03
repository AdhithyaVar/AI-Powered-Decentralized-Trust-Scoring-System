"""
Trust Score Smart Contract
Stores and manages trust scores on blockchain
"""

from typing import Dict, Any, Optional
from datetime import datetime


# Solidity Contract Source Code
TRUST_SCORE_CONTRACT_SOURCE = """
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

contract TrustScoreRegistry {
    struct TrustScore {
        address userAddress;
        uint256 score;
        uint256 timestamp;
        string dataHash; // IPFS hash or data hash
        bool isActive;
    }
    
    // Mappings
    mapping(address => TrustScore[]) private userScores;
    mapping(address => uint256) private latestScoreIndex;
    mapping(address => bool) private registeredUsers;
    
    // Events
    event TrustScoreRecorded(
        address indexed user, 
        uint256 score, 
        uint256 timestamp,
        string dataHash
    );
    event TrustScoreUpdated(
        address indexed user,
        uint256 oldScore,
        uint256 newScore,
        uint256 timestamp
    );
    
    // Owner
    address public owner;
    
    constructor() {
        owner = msg.sender;
    }
    
    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner can call this");
        _;
    }
    
    /**
     * @dev Record a new trust score for a user
     * @param _user User address
     * @param _score Trust score (0-100)
     * @param _dataHash IPFS or data hash
     */
    function recordTrustScore(
        address _user,
        uint256 _score,
        string memory _dataHash
    ) public onlyOwner {
        require(_score <= 100, "Score must be between 0 and 100");
        
        TrustScore memory newScore = TrustScore({
            userAddress: _user,
            score: _score,
            timestamp: block.timestamp,
            dataHash: _dataHash,
            isActive: true
        });
        
        userScores[_user].push(newScore);
        latestScoreIndex[_user] = userScores[_user].length - 1;
        
        if (!registeredUsers[_user]) {
            registeredUsers[_user] = true;
        }
        
        emit TrustScoreRecorded(_user, _score, block.timestamp, _dataHash);
    }
    
    /**
     * @dev Get latest trust score for a user
     * @param _user User address
     * @return score, timestamp, dataHash
     */
    function getLatestTrustScore(address _user) 
        public 
        view 
        returns (uint256, uint256, string memory) 
    {
        require(registeredUsers[_user], "User not registered");
        
        uint256 index = latestScoreIndex[_user];
        TrustScore memory ts = userScores[_user][index];
        
        return (ts.score, ts.timestamp, ts.dataHash);
    }
    
    /**
     * @dev Get trust score history for a user
     * @param _user User address
     * @return Array of scores
     */
    function getTrustScoreHistory(address _user) 
        public 
        view 
        returns (TrustScore[] memory) 
    {
        require(registeredUsers[_user], "User not registered");
        return userScores[_user];
    }
    
    /**
     * @dev Get total number of scores for a user
     * @param _user User address
     * @return Number of scores
     */
    function getUserScoreCount(address _user) 
        public 
        view 
        returns (uint256) 
    {
        return userScores[_user].length;
    }
    
    /**
     * @dev Check if user is registered
     * @param _user User address
     * @return bool
     */
    function isUserRegistered(address _user) 
        public 
        view 
        returns (bool) 
    {
        return registeredUsers[_user];
    }
    
    /**
     * @dev Deactivate a trust score (soft delete)
     * @param _user User address
     * @param _index Score index
     */
    function deactivateScore(address _user, uint256 _index) 
        public 
        onlyOwner 
    {
        require(_index < userScores[_user].length, "Invalid index");
        userScores[_user][_index].isActive = false;
    }
}
"""

# Compiled contract ABI (simplified - would be from compilation)
TRUST_SCORE_ABI = [
    {
        "inputs": [],
        "stateMutability": "nonpayable",
        "type": "constructor"
    },
    {
        "anonymous": False,
        "inputs": [
            {"indexed": True, "internalType": "address", "name": "user", "type": "address"},
            {"indexed": False, "internalType": "uint256", "name": "score", "type": "uint256"},
            {"indexed": False, "internalType": "uint256", "name": "timestamp", "type": "uint256"},
            {"indexed": False, "internalType": "string", "name": "dataHash", "type": "string"}
        ],
        "name": "TrustScoreRecorded",
        "type": "event"
    },
    {
        "inputs": [
            {"internalType": "address", "name": "_user", "type": "address"},
            {"internalType": "uint256", "name": "_score", "type": "uint256"},
            {"internalType": "string", "name": "_dataHash", "type": "string"}
        ],
        "name": "recordTrustScore",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [
            {"internalType": "address", "name": "_user", "type": "address"}
        ],
        "name": "getLatestTrustScore",
        "outputs": [
            {"internalType": "uint256", "name": "", "type": "uint256"},
            {"internalType": "uint256", "name": "", "type": "uint256"},
            {"internalType": "string", "name": "", "type": "string"}
        ],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [
            {"internalType": "address", "name": "_user", "type": "address"}
        ],
        "name": "getTrustScoreHistory",
        "outputs": [
            {
                "components": [
                    {"internalType": "address", "name": "userAddress", "type": "address"},
                    {"internalType": "uint256", "name": "score", "type": "uint256"},
                    {"internalType": "uint256", "name": "timestamp", "type": "uint256"},
                    {"internalType": "string", "name": "dataHash", "type": "string"},
                    {"internalType": "bool", "name": "isActive", "type": "bool"}
                ],
                "internalType": "struct TrustScoreRegistry.TrustScore[]",
                "name": "",
                "type": "tuple[]"
            }
        ],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [
            {"internalType": "address", "name": "_user", "type": "address"}
        ],
        "name": "isUserRegistered",
        "outputs": [
            {"internalType": "bool", "name": "", "type": "bool"}
        ],
        "stateMutability": "view",
        "type": "function"
    }
]


class TrustScoreContract:
    """
    Python wrapper for Trust Score Smart Contract
    """
    
    def __init__(self, contract_manager, contract_address: Optional[str] = None):
        """
        Initialize trust score contract
        
        Args:
            contract_manager: ContractManager instance
            contract_address: Deployed contract address (optional)
        """
        self.manager = contract_manager
        self.contract = None
        
        if contract_address:
            self.load_contract(contract_address)
    
    def load_contract(self, contract_address: str):
        """Load deployed contract"""
        self.contract = self.manager.load_contract(
            contract_address,
            TRUST_SCORE_ABI,
            "trust_score"
        )
        print(f"✅ Trust Score Contract loaded at {contract_address}")
    
    def record_trust_score(self,
                          user_address: str,
                          score: int,
                          data_hash: str) -> Dict[str, Any]:
        """
        Record a trust score on blockchain
        
        Args:
            user_address: User's Ethereum address
            score: Trust score (0-100)
            data_hash: IPFS hash or data hash
            
        Returns:
            Transaction receipt
        """
        if not self.contract:
            raise ValueError("Contract not loaded")
        
        if not 0 <= score <= 100:
            raise ValueError("Score must be between 0 and 100")
        
        return self.manager.send_transaction(
            self.contract,
            'recordTrustScore',
            user_address,
            score,
            data_hash
        )
    
    def get_latest_trust_score(self, user_address: str) -> Dict[str, Any]:
        """
        Get latest trust score for a user
        
        Args:
            user_address: User's Ethereum address
            
        Returns:
            Dictionary with score, timestamp, and data_hash
        """
        if not self.contract:
            raise ValueError("Contract not loaded")
        
        try:
            score, timestamp, data_hash = self.manager.call_function(
                self.contract,
                'getLatestTrustScore',
                user_address
            )
            
            return {
                'score': score,
                'timestamp': datetime.fromtimestamp(timestamp),
                'data_hash': data_hash,
                'user_address': user_address
            }
        except Exception as e:
            # User not registered
            return None
    
    def get_trust_score_history(self, user_address: str) -> list:
        """
        Get trust score history for a user
        
        Args:
            user_address: User's Ethereum address
            
        Returns:
            List of trust score records
        """
        if not self.contract:
            raise ValueError("Contract not loaded")
        
        try:
            history = self.manager.call_function(
                self.contract,
                'getTrustScoreHistory',
                user_address
            )
            
            return [
                {
                    'user_address': record[0],
                    'score': record[1],
                    'timestamp': datetime.fromtimestamp(record[2]),
                    'data_hash': record[3],
                    'is_active': record[4]
                }
                for record in history
            ]
        except Exception as e:
            return []
    
    def is_user_registered(self, user_address: str) -> bool:
        """Check if user is registered"""
        if not self.contract:
            return False
        
        try:
            return self.manager.call_function(
                self.contract,
                'isUserRegistered',
                user_address
            )
        except:
            return False
