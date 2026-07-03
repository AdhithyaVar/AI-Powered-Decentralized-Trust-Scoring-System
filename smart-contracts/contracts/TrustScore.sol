// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/security/ReentrancyGuard.sol";
import "@openzeppelin/contracts/security/Pausable.sol";

/**
 * @title TrustScore
 * @dev Manages immutable trust scores on blockchain with AI oracle integration
 */
contract TrustScore is AccessControl, ReentrancyGuard, Pausable {
    bytes32 public constant ORACLE_ROLE = keccak256("ORACLE_ROLE");
    bytes32 public constant ADMIN_ROLE = keccak256("ADMIN_ROLE");

    struct Score {
        uint256 value;           // Trust score (0-100)
        uint256 timestamp;       // When score was recorded
        uint256 confidence;      // AI model confidence (0-100)
        bytes32 modelHash;       // Hash of ML model version used
        string ipfsHash;         // IPFS hash for detailed data
        bool disputed;           // Whether score is under dispute
    }

    struct UserProfile {
        uint256 totalProjects;
        uint256 completedProjects;
        uint256 totalDisputes;
        uint256 resolvedDisputes;
        uint256 reputationTokens;
        bool isVerified;
        uint256 registrationTime;
    }

    // Mappings
    mapping(address => Score[]) public userScores;
    mapping(address => UserProfile) public profiles;
    mapping(address => mapping(uint256 => bool)) public scoreDisputes;
    
    // Events
    event ScoreRecorded(
        address indexed user,
        uint256 score,
        uint256 confidence,
        bytes32 modelHash,
        uint256 timestamp
    );
    
    event ScoreDisputed(
        address indexed user,
        uint256 scoreIndex,
        address disputedBy,
        uint256 timestamp
    );
    
    event DisputeResolved(
        address indexed user,
        uint256 scoreIndex,
        bool upheld,
        uint256 timestamp
    );
    
    event ProfileUpdated(
        address indexed user,
        uint256 totalProjects,
        uint256 reputationTokens
    );

    constructor() {
        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
        _grantRole(ADMIN_ROLE, msg.sender);
        _grantRole(ORACLE_ROLE, msg.sender);
    }

    /**
     * @dev Record a new trust score (called by AI oracle)
     * @param user Address of the user
     * @param value Trust score value (0-100)
     * @param confidence Model confidence (0-100)
     * @param modelHash Hash of the ML model version
     * @param ipfsHash IPFS hash for detailed score data
     */
    function recordScore(
        address user,
        uint256 value,
        uint256 confidence,
        bytes32 modelHash,
        string memory ipfsHash
    ) external onlyRole(ORACLE_ROLE) whenNotPaused nonReentrant {
        require(user != address(0), "Invalid user address");
        require(value <= 100, "Score must be 0-100");
        require(confidence <= 100, "Confidence must be 0-100");

        Score memory newScore = Score({
            value: value,
            timestamp: block.timestamp,
            confidence: confidence,
            modelHash: modelHash,
            ipfsHash: ipfsHash,
            disputed: false
        });

        userScores[user].push(newScore);

        emit ScoreRecorded(user, value, confidence, modelHash, block.timestamp);
    }

    /**
     * @dev Get latest trust score for a user
     * @param user Address of the user
     * @return Latest trust score
     */
    function getLatestScore(address user) external view returns (Score memory) {
        require(userScores[user].length > 0, "No scores found");
        return userScores[user][userScores[user].length - 1];
    }

    /**
     * @dev Get score history for a user
     * @param user Address of the user
     * @return Array of all scores
     */
    function getScoreHistory(address user) external view returns (Score[] memory) {
        return userScores[user];
    }

    /**
     * @dev Dispute a trust score
     * @param user Address whose score is disputed
     * @param scoreIndex Index of the score to dispute
     */
    function disputeScore(address user, uint256 scoreIndex) 
        external 
        whenNotPaused 
        nonReentrant 
    {
        require(scoreIndex < userScores[user].length, "Invalid score index");
        require(!userScores[user][scoreIndex].disputed, "Already disputed");
        require(!scoreDisputes[user][scoreIndex], "Dispute already filed");

        userScores[user][scoreIndex].disputed = true;
        scoreDisputes[user][scoreIndex] = true;
        profiles[user].totalDisputes++;

        emit ScoreDisputed(user, scoreIndex, msg.sender, block.timestamp);
    }

    /**
     * @dev Resolve a disputed score
     * @param user Address whose score was disputed
     * @param scoreIndex Index of the disputed score
     * @param upheld Whether the dispute was upheld
     */
    function resolveDispute(
        address user,
        uint256 scoreIndex,
        bool upheld
    ) external onlyRole(ADMIN_ROLE) whenNotPaused nonReentrant {
        require(scoreIndex < userScores[user].length, "Invalid score index");
        require(userScores[user][scoreIndex].disputed, "Not disputed");

        userScores[user][scoreIndex].disputed = false;
        
        if (upheld) {
            profiles[user].resolvedDisputes++;
        }

        emit DisputeResolved(user, scoreIndex, upheld, block.timestamp);
    }

    /**
     * @dev Update user profile
     * @param user Address of the user
     * @param totalProjects Total projects count
     * @param completedProjects Completed projects count
     * @param reputationTokens Reputation tokens to add
     */
    function updateProfile(
        address user,
        uint256 totalProjects,
        uint256 completedProjects,
        uint256 reputationTokens
    ) external onlyRole(ORACLE_ROLE) whenNotPaused {
        UserProfile storage profile = profiles[user];
        
        if (profile.registrationTime == 0) {
            profile.registrationTime = block.timestamp;
        }
        
        profile.totalProjects = totalProjects;
        profile.completedProjects = completedProjects;
        profile.reputationTokens += reputationTokens;

        emit ProfileUpdated(user, totalProjects, reputationTokens);
    }

    /**
     * @dev Verify a user
     * @param user Address to verify
     */
    function verifyUser(address user) external onlyRole(ADMIN_ROLE) {
        profiles[user].isVerified = true;
    }

    /**
     * @dev Get user profile
     * @param user Address of the user
     * @return UserProfile struct
     */
    function getProfile(address user) external view returns (UserProfile memory) {
        return profiles[user];
    }

    /**
     * @dev Calculate trust rating (0-5 stars)
     * @param user Address of the user
     * @return rating Trust rating out of 5
     */
    function getTrustRating(address user) external view returns (uint256 rating) {
        if (userScores[user].length == 0) return 0;
        
        Score memory latestScore = userScores[user][userScores[user].length - 1];
        
        // Convert score (0-100) to rating (0-5)
        if (latestScore.value >= 90) return 5;
        if (latestScore.value >= 75) return 4;
        if (latestScore.value >= 60) return 3;
        if (latestScore.value >= 40) return 2;
        if (latestScore.value >= 20) return 1;
        return 0;
    }

    /**
     * @dev Pause contract (emergency)
     */
    function pause() external onlyRole(ADMIN_ROLE) {
        _pause();
    }

    /**
     * @dev Unpause contract
     */
    function unpause() external onlyRole(ADMIN_ROLE) {
        _unpause();
    }

    /**
     * @dev Add oracle address
     * @param oracle Address to grant oracle role
     */
    function addOracle(address oracle) external onlyRole(ADMIN_ROLE) {
        grantRole(ORACLE_ROLE, oracle);
    }

    /**
     * @dev Remove oracle address
     * @param oracle Address to revoke oracle role
     */
    function removeOracle(address oracle) external onlyRole(ADMIN_ROLE) {
        revokeRole(ORACLE_ROLE, oracle);
    }
}
