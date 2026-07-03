"""
Payment Smart Contract
Milestone-based payment automation with escrow
"""

from typing import Dict, Any, Optional, List
from enum import Enum


class PaymentStatus(Enum):
    """Payment status enum"""
    PENDING = 0
    ESCROWED = 1
    RELEASED = 2
    DISPUTED = 3
    REFUNDED = 4


# Solidity Contract Source
PAYMENT_CONTRACT_SOURCE = """
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

contract MilestonePayment {
    enum PaymentStatus { Pending, Escrowed, Released, Disputed, Refunded }
    
    struct Milestone {
        uint256 projectId;
        address client;
        address freelancer;
        uint256 amount;
        string description;
        uint256 deadline;
        PaymentStatus status;
        uint256 createdAt;
        uint256 releasedAt;
        bool exists;
    }
    
    // State variables
    mapping(uint256 => Milestone) public milestones;
    mapping(uint256 => uint256[]) public projectMilestones;
    uint256 public milestoneCounter;
    address public owner;
    
    // Events
    event MilestoneCreated(
        uint256 indexed milestoneId,
        uint256 indexed projectId,
        address indexed client,
        address freelancer,
        uint256 amount
    );
    
    event FundsEscrowed(
        uint256 indexed milestoneId,
        uint256 amount,
        uint256 timestamp
    );
    
    event PaymentReleased(
        uint256 indexed milestoneId,
        address indexed freelancer,
        uint256 amount,
        uint256 timestamp
    );
    
    event PaymentDisputed(
        uint256 indexed milestoneId,
        uint256 timestamp
    );
    
    event PaymentRefunded(
        uint256 indexed milestoneId,
        address indexed client,
        uint256 amount,
        uint256 timestamp
    );
    
    constructor() {
        owner = msg.sender;
        milestoneCounter = 0;
    }
    
    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner");
        _;
    }
    
    modifier onlyClient(uint256 _milestoneId) {
        require(
            milestones[_milestoneId].client == msg.sender,
            "Only client"
        );
        _;
    }
    
    modifier milestoneExists(uint256 _milestoneId) {
        require(milestones[_milestoneId].exists, "Milestone not found");
        _;
    }
    
    /**
     * @dev Create a new milestone
     */
    function createMilestone(
        uint256 _projectId,
        address _freelancer,
        uint256 _amount,
        string memory _description,
        uint256 _deadline
    ) external payable returns (uint256) {
        require(_freelancer != address(0), "Invalid freelancer");
        require(_amount > 0, "Amount must be > 0");
        require(msg.value == _amount, "Must send exact amount");
        
        milestoneCounter++;
        uint256 milestoneId = milestoneCounter;
        
        milestones[milestoneId] = Milestone({
            projectId: _projectId,
            client: msg.sender,
            freelancer: _freelancer,
            amount: _amount,
            description: _description,
            deadline: _deadline,
            status: PaymentStatus.Escrowed,
            createdAt: block.timestamp,
            releasedAt: 0,
            exists: true
        });
        
        projectMilestones[_projectId].push(milestoneId);
        
        emit MilestoneCreated(
            milestoneId,
            _projectId,
            msg.sender,
            _freelancer,
            _amount
        );
        
        emit FundsEscrowed(milestoneId, _amount, block.timestamp);
        
        return milestoneId;
    }
    
    /**
     * @dev Release payment to freelancer
     */
    function releasePayment(uint256 _milestoneId)
        external
        onlyClient(_milestoneId)
        milestoneExists(_milestoneId)
    {
        Milestone storage milestone = milestones[_milestoneId];
        
        require(
            milestone.status == PaymentStatus.Escrowed,
            "Payment not in escrow"
        );
        
        milestone.status = PaymentStatus.Released;
        milestone.releasedAt = block.timestamp;
        
        // Transfer funds to freelancer
        payable(milestone.freelancer).transfer(milestone.amount);
        
        emit PaymentReleased(
            _milestoneId,
            milestone.freelancer,
            milestone.amount,
            block.timestamp
        );
    }
    
    /**
     * @dev Dispute a payment
     */
    function disputePayment(uint256 _milestoneId)
        external
        milestoneExists(_milestoneId)
    {
        Milestone storage milestone = milestones[_milestoneId];
        
        require(
            msg.sender == milestone.client || 
            msg.sender == milestone.freelancer,
            "Not authorized"
        );
        
        require(
            milestone.status == PaymentStatus.Escrowed,
            "Can only dispute escrowed payment"
        );
        
        milestone.status = PaymentStatus.Disputed;
        
        emit PaymentDisputed(_milestoneId, block.timestamp);
    }
    
    /**
     * @dev Resolve dispute (owner/arbitrator only)
     */
    function resolveDispute(
        uint256 _milestoneId,
        bool _favorFreelancer
    ) external onlyOwner milestoneExists(_milestoneId) {
        Milestone storage milestone = milestones[_milestoneId];
        
        require(
            milestone.status == PaymentStatus.Disputed,
            "Not disputed"
        );
        
        if (_favorFreelancer) {
            milestone.status = PaymentStatus.Released;
            payable(milestone.freelancer).transfer(milestone.amount);
            
            emit PaymentReleased(
                _milestoneId,
                milestone.freelancer,
                milestone.amount,
                block.timestamp
            );
        } else {
            milestone.status = PaymentStatus.Refunded;
            payable(milestone.client).transfer(milestone.amount);
            
            emit PaymentRefunded(
                _milestoneId,
                milestone.client,
                milestone.amount,
                block.timestamp
            );
        }
    }
    
    /**
     * @dev Get milestone details
     */
    function getMilestone(uint256 _milestoneId)
        external
        view
        milestoneExists(_milestoneId)
        returns (
            uint256 projectId,
            address client,
            address freelancer,
            uint256 amount,
            string memory description,
            uint256 deadline,
            PaymentStatus status,
            uint256 createdAt
        )
    {
        Milestone memory m = milestones[_milestoneId];
        return (
            m.projectId,
            m.client,
            m.freelancer,
            m.amount,
            m.description,
            m.deadline,
            m.status,
            m.createdAt
        );
    }
    
    /**
     * @dev Get milestones for a project
     */
    function getProjectMilestones(uint256 _projectId)
        external
        view
        returns (uint256[] memory)
    {
        return projectMilestones[_projectId];
    }
    
    /**
     * @dev Get contract balance
     */
    function getBalance() external view returns (uint256) {
        return address(this).balance;
    }
}
"""

# Contract ABI
PAYMENT_CONTRACT_ABI = [
    {
        "inputs": [],
        "stateMutability": "nonpayable",
        "type": "constructor"
    },
    {
        "anonymous": False,
        "inputs": [
            {"indexed": True, "name": "milestoneId", "type": "uint256"},
            {"indexed": True, "name": "projectId", "type": "uint256"},
            {"indexed": True, "name": "client", "type": "address"},
            {"indexed": False, "name": "freelancer", "type": "address"},
            {"indexed": False, "name": "amount", "type": "uint256"}
        ],
        "name": "MilestoneCreated",
        "type": "event"
    },
    {
        "inputs": [
            {"name": "_projectId", "type": "uint256"},
            {"name": "_freelancer", "type": "address"},
            {"name": "_amount", "type": "uint256"},
            {"name": "_description", "type": "string"},
            {"name": "_deadline", "type": "uint256"}
        ],
        "name": "createMilestone",
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "payable",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "_milestoneId", "type": "uint256"}
        ],
        "name": "releasePayment",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "_milestoneId", "type": "uint256"}
        ],
        "name": "disputePayment",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "_milestoneId", "type": "uint256"},
            {"name": "_favorFreelancer", "type": "bool"}
        ],
        "name": "resolveDispute",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "_milestoneId", "type": "uint256"}
        ],
        "name": "getMilestone",
        "outputs": [
            {"name": "projectId", "type": "uint256"},
            {"name": "client", "type": "address"},
            {"name": "freelancer", "type": "address"},
            {"name": "amount", "type": "uint256"},
            {"name": "description", "type": "string"},
            {"name": "deadline", "type": "uint256"},
            {"name": "status", "type": "uint8"},
            {"name": "createdAt", "type": "uint256"}
        ],
        "stateMutability": "view",
        "type": "function"
    }
]


class PaymentContract:
    """
    Python wrapper for Milestone Payment Smart Contract
    """
    
    def __init__(self, contract_manager, contract_address: Optional[str] = None):
        """Initialize payment contract"""
        self.manager = contract_manager
        self.contract = None
        
        if contract_address:
            self.load_contract(contract_address)
    
    def load_contract(self, contract_address: str):
        """Load deployed contract"""
        self.contract = self.manager.load_contract(
            contract_address,
            PAYMENT_CONTRACT_ABI,
            "payment"
        )
        print(f"✅ Payment Contract loaded at {contract_address}")
    
    def create_milestone(self,
                        project_id: int,
                        freelancer_address: str,
                        amount_eth: float,
                        description: str,
                        deadline_timestamp: int) -> Dict[str, Any]:
        """
        Create a new milestone with escrowed payment
        
        Args:
            project_id: Project ID
            freelancer_address: Freelancer's address
            amount_eth: Amount in ETH
            description: Milestone description
            deadline_timestamp: Unix timestamp
            
        Returns:
            Transaction receipt with milestone ID
        """
        if not self.contract:
            raise ValueError("Contract not loaded")
        
        amount_wei = self.manager.to_wei(amount_eth, 'ether')
        
        result = self.manager.send_transaction(
            self.contract,
            'createMilestone',
            project_id,
            freelancer_address,
            amount_wei,
            description,
            deadline_timestamp,
            value=amount_wei
        )
        
        return result
    
    def release_payment(self, milestone_id: int) -> Dict[str, Any]:
        """Release escrowed payment to freelancer"""
        if not self.contract:
            raise ValueError("Contract not loaded")
        
        return self.manager.send_transaction(
            self.contract,
            'releasePayment',
            milestone_id
        )
    
    def dispute_payment(self, milestone_id: int) -> Dict[str, Any]:
        """Dispute a milestone payment"""
        if not self.contract:
            raise ValueError("Contract not loaded")
        
        return self.manager.send_transaction(
            self.contract,
            'disputePayment',
            milestone_id
        )
    
    def resolve_dispute(self, 
                       milestone_id: int,
                       favor_freelancer: bool) -> Dict[str, Any]:
        """Resolve a disputed payment (owner only)"""
        if not self.contract:
            raise ValueError("Contract not loaded")
        
        return self.manager.send_transaction(
            self.contract,
            'resolveDispute',
            milestone_id,
            favor_freelancer
        )
    
    def get_milestone(self, milestone_id: int) -> Dict[str, Any]:
        """Get milestone details"""
        if not self.contract:
            raise ValueError("Contract not loaded")
        
        result = self.manager.call_function(
            self.contract,
            'getMilestone',
            milestone_id
        )
        
        return {
            'project_id': result[0],
            'client': result[1],
            'freelancer': result[2],
            'amount_eth': self.manager.from_wei(result[3], 'ether'),
            'description': result[4],
            'deadline': result[5],
            'status': PaymentStatus(result[6]),
            'created_at': result[7]
        }
