// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/security/ReentrancyGuard.sol";
import "@openzeppelin/contracts/security/Pausable.sol";

/**
 * @title ProjectEscrow
 * @dev Manages milestone-based payments with automated dispute resolution
 */
contract ProjectEscrow is AccessControl, ReentrancyGuard, Pausable {
    bytes32 public constant ORACLE_ROLE = keccak256("ORACLE_ROLE");
    bytes32 public constant ARBITER_ROLE = keccak256("ARBITER_ROLE");

    enum ProjectStatus { Active, Completed, Disputed, Cancelled, Resolved }
    enum MilestoneStatus { Pending, Completed, Disputed, Paid, Cancelled }

    struct Milestone {
        uint256 amount;
        string description;
        uint256 deadline;
        MilestoneStatus status;
        bool approvedByClient;
        bool approvedByFreelancer;
        uint256 completedAt;
    }

    struct Project {
        address client;
        address freelancer;
        uint256 totalAmount;
        uint256 paidAmount;
        ProjectStatus status;
        uint256 createdAt;
        uint256 deadline;
        Milestone[] milestones;
        uint256 platformFeePercent; // Fee in basis points (100 = 1%)
        bool autoRelease;
        uint256 autoReleaseTime; // Hours after completion
    }

    struct DisputeInfo {
        uint256 projectId;
        uint256 milestoneIndex;
        address initiator;
        string reason;
        uint256 timestamp;
        bool resolved;
        address winner;
    }

    // State variables
    mapping(uint256 => Project) public projects;
    mapping(uint256 => DisputeInfo) public disputes;
    uint256 public projectCounter;
    uint256 public disputeCounter;
    uint256 public platformFeePercent = 250; // 2.5%
    address public platformWallet;

    // Events
    event ProjectCreated(
        uint256 indexed projectId,
        address indexed client,
        address indexed freelancer,
        uint256 totalAmount
    );

    event MilestoneAdded(
        uint256 indexed projectId,
        uint256 milestoneIndex,
        uint256 amount,
        uint256 deadline
    );

    event MilestoneCompleted(
        uint256 indexed projectId,
        uint256 milestoneIndex,
        uint256 timestamp
    );

    event MilestoneApproved(
        uint256 indexed projectId,
        uint256 milestoneIndex,
        address approver
    );

    event PaymentReleased(
        uint256 indexed projectId,
        uint256 milestoneIndex,
        uint256 amount,
        address recipient
    );

    event DisputeRaised(
        uint256 indexed disputeId,
        uint256 indexed projectId,
        uint256 milestoneIndex,
        address initiator
    );

    event DisputeResolved(
        uint256 indexed disputeId,
        address winner,
        uint256 timestamp
    );

    event ProjectCompleted(uint256 indexed projectId, uint256 timestamp);
    event ProjectCancelled(uint256 indexed projectId, uint256 timestamp);

    constructor(address _platformWallet) {
        require(_platformWallet != address(0), "Invalid platform wallet");
        platformWallet = _platformWallet;
        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
        _grantRole(ARBITER_ROLE, msg.sender);
    }

    /**
     * @dev Create a new project with escrow
     * @param freelancer Address of the freelancer
     * @param deadline Project deadline timestamp
     * @param autoRelease Enable auto-release of payments
     * @param autoReleaseTime Hours after milestone completion to auto-release
     */
    function createProject(
        address freelancer,
        uint256 deadline,
        bool autoRelease,
        uint256 autoReleaseTime
    ) external payable whenNotPaused nonReentrant returns (uint256) {
        require(freelancer != address(0), "Invalid freelancer address");
        require(msg.value > 0, "Must deposit funds");
        require(deadline > block.timestamp, "Invalid deadline");

        uint256 projectId = projectCounter++;

        Project storage project = projects[projectId];
        project.client = msg.sender;
        project.freelancer = freelancer;
        project.totalAmount = msg.value;
        project.status = ProjectStatus.Active;
        project.createdAt = block.timestamp;
        project.deadline = deadline;
        project.platformFeePercent = platformFeePercent;
        project.autoRelease = autoRelease;
        project.autoReleaseTime = autoReleaseTime * 1 hours;

        emit ProjectCreated(projectId, msg.sender, freelancer, msg.value);

        return projectId;
    }

    /**
     * @dev Add milestone to a project
     * @param projectId Project ID
     * @param amount Milestone amount
     * @param description Milestone description
     * @param deadline Milestone deadline
     */
    function addMilestone(
        uint256 projectId,
        uint256 amount,
        string memory description,
        uint256 deadline
    ) external whenNotPaused {
        Project storage project = projects[projectId];
        require(msg.sender == project.client, "Only client can add milestones");
        require(project.status == ProjectStatus.Active, "Project not active");
        require(amount > 0, "Invalid amount");
        require(deadline > block.timestamp, "Invalid deadline");

        uint256 allocatedAmount = project.paidAmount;
        for (uint256 i = 0; i < project.milestones.length; i++) {
            allocatedAmount += project.milestones[i].amount;
        }
        require(allocatedAmount + amount <= project.totalAmount, "Exceeds total amount");

        Milestone memory milestone = Milestone({
            amount: amount,
            description: description,
            deadline: deadline,
            status: MilestoneStatus.Pending,
            approvedByClient: false,
            approvedByFreelancer: false,
            completedAt: 0
        });

        project.milestones.push(milestone);

        emit MilestoneAdded(projectId, project.milestones.length - 1, amount, deadline);
    }

    /**
     * @dev Mark milestone as completed (by freelancer)
     * @param projectId Project ID
     * @param milestoneIndex Milestone index
     */
    function completeMilestone(
        uint256 projectId,
        uint256 milestoneIndex
    ) external whenNotPaused nonReentrant {
        Project storage project = projects[projectId];
        require(msg.sender == project.freelancer, "Only freelancer can mark complete");
        require(milestoneIndex < project.milestones.length, "Invalid milestone");
        
        Milestone storage milestone = project.milestones[milestoneIndex];
        require(milestone.status == MilestoneStatus.Pending, "Already completed");

        milestone.status = MilestoneStatus.Completed;
        milestone.completedAt = block.timestamp;
        milestone.approvedByFreelancer = true;

        emit MilestoneCompleted(projectId, milestoneIndex, block.timestamp);

        // Auto-release if enabled
        if (project.autoRelease) {
            _scheduleAutoRelease(projectId, milestoneIndex);
        }
    }

    /**
     * @dev Approve milestone and release payment
     * @param projectId Project ID
     * @param milestoneIndex Milestone index
     */
    function approveMilestone(
        uint256 projectId,
        uint256 milestoneIndex
    ) external whenNotPaused nonReentrant {
        Project storage project = projects[projectId];
        require(msg.sender == project.client, "Only client can approve");
        require(milestoneIndex < project.milestones.length, "Invalid milestone");
        
        Milestone storage milestone = project.milestones[milestoneIndex];
        require(milestone.status == MilestoneStatus.Completed, "Not completed");

        milestone.approvedByClient = true;

        // Both parties approved, release payment
        if (milestone.approvedByClient && milestone.approvedByFreelancer) {
            _releasePayment(projectId, milestoneIndex);
        }

        emit MilestoneApproved(projectId, milestoneIndex, msg.sender);
    }

    /**
     * @dev Internal function to release payment
     * @param projectId Project ID
     * @param milestoneIndex Milestone index
     */
    function _releasePayment(uint256 projectId, uint256 milestoneIndex) internal {
        Project storage project = projects[projectId];
        Milestone storage milestone = project.milestones[milestoneIndex];

        require(milestone.status != MilestoneStatus.Paid, "Already paid");

        uint256 amount = milestone.amount;
        uint256 platformFee = (amount * project.platformFeePercent) / 10000;
        uint256 freelancerAmount = amount - platformFee;

        milestone.status = MilestoneStatus.Paid;
        project.paidAmount += amount;

        // Transfer funds
        (bool successFreelancer, ) = project.freelancer.call{value: freelancerAmount}("");
        require(successFreelancer, "Transfer to freelancer failed");

        (bool successPlatform, ) = platformWallet.call{value: platformFee}("");
        require(successPlatform, "Transfer to platform failed");

        emit PaymentReleased(projectId, milestoneIndex, amount, project.freelancer);

        // Check if project is completed
        _checkProjectCompletion(projectId);
    }

    /**
     * @dev Schedule auto-release (simplified version)
     * @param projectId Project ID
     * @param milestoneIndex Milestone index
     */
    function _scheduleAutoRelease(uint256 projectId, uint256 milestoneIndex) internal {
        // In production, use Chainlink Automation or similar
        // For now, this is a placeholder that can be triggered manually
    }

    /**
     * @dev Trigger auto-release for a milestone (after time elapsed)
     * @param projectId Project ID
     * @param milestoneIndex Milestone index
     */
    function triggerAutoRelease(
        uint256 projectId,
        uint256 milestoneIndex
    ) external whenNotPaused nonReentrant {
        Project storage project = projects[projectId];
        Milestone storage milestone = project.milestones[milestoneIndex];

        require(project.autoRelease, "Auto-release not enabled");
        require(milestone.status == MilestoneStatus.Completed, "Not completed");
        require(
            block.timestamp >= milestone.completedAt + project.autoReleaseTime,
            "Auto-release time not reached"
        );

        milestone.approvedByClient = true;
        _releasePayment(projectId, milestoneIndex);
    }

    /**
     * @dev Raise a dispute for a milestone
     * @param projectId Project ID
     * @param milestoneIndex Milestone index
     * @param reason Dispute reason
     */
    function raiseDispute(
        uint256 projectId,
        uint256 milestoneIndex,
        string memory reason
    ) external whenNotPaused nonReentrant returns (uint256) {
        Project storage project = projects[projectId];
        require(
            msg.sender == project.client || msg.sender == project.freelancer,
            "Not authorized"
        );
        require(milestoneIndex < project.milestones.length, "Invalid milestone");

        Milestone storage milestone = project.milestones[milestoneIndex];
        milestone.status = MilestoneStatus.Disputed;
        project.status = ProjectStatus.Disputed;

        uint256 disputeId = disputeCounter++;
        disputes[disputeId] = DisputeInfo({
            projectId: projectId,
            milestoneIndex: milestoneIndex,
            initiator: msg.sender,
            reason: reason,
            timestamp: block.timestamp,
            resolved: false,
            winner: address(0)
        });

        emit DisputeRaised(disputeId, projectId, milestoneIndex, msg.sender);

        return disputeId;
    }

    /**
     * @dev Resolve a dispute (by arbiter/admin)
     * @param disputeId Dispute ID
     * @param winner Address of the dispute winner
     */
    function resolveDispute(
        uint256 disputeId,
        address winner
    ) external onlyRole(ARBITER_ROLE) whenNotPaused nonReentrant {
        DisputeInfo storage dispute = disputes[disputeId];
        require(!dispute.resolved, "Already resolved");

        Project storage project = projects[dispute.projectId];
        require(
            winner == project.client || winner == project.freelancer,
            "Invalid winner"
        );

        dispute.resolved = true;
        dispute.winner = winner;

        Milestone storage milestone = project.milestones[dispute.milestoneIndex];

        if (winner == project.freelancer) {
            // Freelancer wins - release payment
            milestone.approvedByClient = true;
            milestone.approvedByFreelancer = true;
            _releasePayment(dispute.projectId, dispute.milestoneIndex);
        } else {
            // Client wins - cancel milestone
            milestone.status = MilestoneStatus.Cancelled;
        }

        project.status = ProjectStatus.Resolved;

        emit DisputeResolved(disputeId, winner, block.timestamp);
    }

    /**
     * @dev Check if all milestones are paid and complete project
     * @param projectId Project ID
     */
    function _checkProjectCompletion(uint256 projectId) internal {
        Project storage project = projects[projectId];
        
        bool allPaid = true;
        for (uint256 i = 0; i < project.milestones.length; i++) {
            if (project.milestones[i].status != MilestoneStatus.Paid &&
                project.milestones[i].status != MilestoneStatus.Cancelled) {
                allPaid = false;
                break;
            }
        }

        if (allPaid && project.milestones.length > 0) {
            project.status = ProjectStatus.Completed;
            emit ProjectCompleted(projectId, block.timestamp);
        }
    }

    /**
     * @dev Cancel project and refund remaining funds
     * @param projectId Project ID
     */
    function cancelProject(uint256 projectId) 
        external 
        whenNotPaused 
        nonReentrant 
    {
        Project storage project = projects[projectId];
        require(msg.sender == project.client, "Only client can cancel");
        require(project.status == ProjectStatus.Active, "Cannot cancel");

        project.status = ProjectStatus.Cancelled;

        // Refund unpaid amount
        uint256 refundAmount = project.totalAmount - project.paidAmount;
        if (refundAmount > 0) {
            (bool success, ) = project.client.call{value: refundAmount}("");
            require(success, "Refund failed");
        }

        emit ProjectCancelled(projectId, block.timestamp);
    }

    /**
     * @dev Get project details
     * @param projectId Project ID
     */
    function getProject(uint256 projectId) 
        external 
        view 
        returns (
            address client,
            address freelancer,
            uint256 totalAmount,
            uint256 paidAmount,
            ProjectStatus status,
            uint256 milestoneCount
        ) 
    {
        Project storage project = projects[projectId];
        return (
            project.client,
            project.freelancer,
            project.totalAmount,
            project.paidAmount,
            project.status,
            project.milestones.length
        );
    }

    /**
     * @dev Get milestone details
     * @param projectId Project ID
     * @param milestoneIndex Milestone index
     */
    function getMilestone(uint256 projectId, uint256 milestoneIndex)
        external
        view
        returns (Milestone memory)
    {
        require(milestoneIndex < projects[projectId].milestones.length, "Invalid milestone");
        return projects[projectId].milestones[milestoneIndex];
    }

    /**
     * @dev Update platform fee
     * @param newFeePercent New fee in basis points
     */
    function updatePlatformFee(uint256 newFeePercent) 
        external 
        onlyRole(DEFAULT_ADMIN_ROLE) 
    {
        require(newFeePercent <= 1000, "Fee too high"); // Max 10%
        platformFeePercent = newFeePercent;
    }

    /**
     * @dev Add arbiter
     * @param arbiter Address to grant arbiter role
     */
    function addArbiter(address arbiter) external onlyRole(DEFAULT_ADMIN_ROLE) {
        grantRole(ARBITER_ROLE, arbiter);
    }

    /**
     * @dev Emergency pause
     */
    function pause() external onlyRole(DEFAULT_ADMIN_ROLE) {
        _pause();
    }

    /**
     * @dev Unpause
     */
    function unpause() external onlyRole(DEFAULT_ADMIN_ROLE) {
        _unpause();
    }

    // Receive function to accept ETH
    receive() external payable {}
}
