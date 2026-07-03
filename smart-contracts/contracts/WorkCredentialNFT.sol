// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC721/ERC721.sol";
import "@openzeppelin/contracts/token/ERC721/extensions/ERC721URIStorage.sol";
import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/utils/Counters.sol";

/**
 * @title WorkCredentialNFT
 * @dev NFT-based proof of work credentials for freelancers
 */
contract WorkCredentialNFT is ERC721, ERC721URIStorage, AccessControl {
    using Counters for Counters.Counter;

    bytes32 public constant MINTER_ROLE = keccak256("MINTER_ROLE");
    Counters.Counter private _tokenIdCounter;

    enum CredentialType { 
        ProjectCompletion,
        HighQualityWork,
        FastDelivery,
        ExcellentCommunication,
        DisputeFreeRecord,
        HighValueProject,
        LongTermClient,
        TrustMilestone
    }

    struct Credential {
        CredentialType credType;
        uint256 projectId;
        uint256 value;           // Project value or metric value
        uint256 issuedAt;
        address issuer;          // Who issued the credential
        string projectTitle;
        uint256 trustScoreAtTime;
        string ipfsMetadata;     // Detailed metadata on IPFS
        bool verified;
    }

    // Mappings
    mapping(uint256 => Credential) public credentials;
    mapping(address => uint256[]) public userCredentials;
    mapping(address => mapping(CredentialType => uint256)) public credentialCounts;

    // Events
    event CredentialMinted(
        uint256 indexed tokenId,
        address indexed recipient,
        CredentialType credType,
        uint256 projectId,
        uint256 timestamp
    );

    event CredentialVerified(
        uint256 indexed tokenId,
        address verifier,
        uint256 timestamp
    );

    constructor() ERC721("Work Credential", "WCRED") {
        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
        _grantRole(MINTER_ROLE, msg.sender);
    }

    /**
     * @dev Mint a new work credential NFT
     * @param recipient Address to receive the NFT
     * @param credType Type of credential
     * @param projectId Associated project ID
     * @param value Metric value (project value, score, etc.)
     * @param projectTitle Project title
     * @param trustScore User's trust score at time of issuance
     * @param ipfsMetadata IPFS hash for detailed metadata
     */
    function mintCredential(
        address recipient,
        CredentialType credType,
        uint256 projectId,
        uint256 value,
        string memory projectTitle,
        uint256 trustScore,
        string memory ipfsMetadata,
        string memory tokenURI
    ) external onlyRole(MINTER_ROLE) returns (uint256) {
        require(recipient != address(0), "Invalid recipient");

        uint256 tokenId = _tokenIdCounter.current();
        _tokenIdCounter.increment();

        _safeMint(recipient, tokenId);
        _setTokenURI(tokenId, tokenURI);

        credentials[tokenId] = Credential({
            credType: credType,
            projectId: projectId,
            value: value,
            issuedAt: block.timestamp,
            issuer: msg.sender,
            projectTitle: projectTitle,
            trustScoreAtTime: trustScore,
            ipfsMetadata: ipfsMetadata,
            verified: false
        });

        userCredentials[recipient].push(tokenId);
        credentialCounts[recipient][credType]++;

        emit CredentialMinted(tokenId, recipient, credType, projectId, block.timestamp);

        return tokenId;
    }

    /**
     * @dev Verify a credential
     * @param tokenId Token ID to verify
     */
    function verifyCredential(uint256 tokenId) 
        external 
        onlyRole(DEFAULT_ADMIN_ROLE) 
    {
        require(_exists(tokenId), "Token does not exist");
        credentials[tokenId].verified = true;

        emit CredentialVerified(tokenId, msg.sender, block.timestamp);
    }

    /**
     * @dev Get credential details
     * @param tokenId Token ID
     */
    function getCredential(uint256 tokenId) 
        external 
        view 
        returns (Credential memory) 
    {
        require(_exists(tokenId), "Token does not exist");
        return credentials[tokenId];
    }

    /**
     * @dev Get all credentials for a user
     * @param user User address
     */
    function getUserCredentials(address user) 
        external 
        view 
        returns (uint256[] memory) 
    {
        return userCredentials[user];
    }

    /**
     * @dev Get credential count by type for a user
     * @param user User address
     * @param credType Credential type
     */
    function getCredentialCount(address user, CredentialType credType) 
        external 
        view 
        returns (uint256) 
    {
        return credentialCounts[user][credType];
    }

    /**
     * @dev Get total credentials for a user
     * @param user User address
     */
    function getTotalCredentials(address user) 
        external 
        view 
        returns (uint256) 
    {
        return userCredentials[user].length;
    }

    /**
     * @dev Check if user has specific credential type
     * @param user User address
     * @param credType Credential type
     */
    function hasCredentialType(address user, CredentialType credType) 
        external 
        view 
        returns (bool) 
    {
        return credentialCounts[user][credType] > 0;
    }

    /**
     * @dev Override required for ERC721URIStorage
     */
    function _burn(uint256 tokenId) 
        internal 
        override(ERC721, ERC721URIStorage) 
    {
        super._burn(tokenId);
    }

    /**
     * @dev Override required for ERC721URIStorage
     */
    function tokenURI(uint256 tokenId)
        public
        view
        override(ERC721, ERC721URIStorage)
        returns (string memory)
    {
        return super.tokenURI(tokenId);
    }

    /**
     * @dev Override required for AccessControl
     */
    function supportsInterface(bytes4 interfaceId)
        public
        view
        override(ERC721, ERC721URIStorage, AccessControl)
        returns (bool)
    {
        return super.supportsInterface(interfaceId);
    }

    /**
     * @dev Add minter role
     * @param minter Address to grant minter role
     */
    function addMinter(address minter) external onlyRole(DEFAULT_ADMIN_ROLE) {
        grantRole(MINTER_ROLE, minter);
    }

    /**
     * @dev Remove minter role
     * @param minter Address to revoke minter role
     */
    function removeMinter(address minter) external onlyRole(DEFAULT_ADMIN_ROLE) {
        revokeRole(MINTER_ROLE, minter);
    }

    /**
     * @dev Prevent transfers (Soulbound-like)
     * Credentials are non-transferable to maintain authenticity
     */
    function _beforeTokenTransfer(
        address from,
        address to,
        uint256 tokenId,
        uint256 batchSize
    ) internal virtual override {
        require(from == address(0) || to == address(0), "Credentials are non-transferable");
        super._beforeTokenTransfer(from, to, tokenId, batchSize);
    }
}
