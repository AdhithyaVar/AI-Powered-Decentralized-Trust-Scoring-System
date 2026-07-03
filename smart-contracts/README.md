# Smart Contracts - Trust Scoring System

Ethereum smart contracts for decentralized trust management, escrow payments, and work credentials.

## 📋 Overview

This directory contains three main smart contracts:

1. **TrustScore.sol** - Immutable on-chain trust score storage
2. **ProjectEscrow.sol** - Milestone-based payment escrow with automated dispute resolution
3. **WorkCredentialNFT.sol** - Soulbound NFT credentials for work achievements

## 🏗️ Architecture

```
smart-contracts/
├── contracts/              # Solidity contracts
│   ├── TrustScore.sol
│   ├── ProjectEscrow.sol
│   └── WorkCredentialNFT.sol
├── scripts/               # Deployment scripts
│   └── deploy.js
├── test/                  # Contract tests
├── deployments/           # Deployment records
├── hardhat.config.js      # Hardhat configuration
└── package.json           # Dependencies
```

## 🚀 Quick Start

### Prerequisites

- Node.js 16+
- npm or yarn
- MetaMask or similar Web3 wallet
- Ethereum testnet ETH (for deployment)

### Installation

```bash
cd smart-contracts

# Install dependencies
npm install

# Compile contracts
npm run compile
```

### Local Development

```bash
# Start local Hardhat node
npm run node

# In another terminal, deploy contracts
npm run deploy:local
```

### Testnet Deployment

```bash
# Set up environment variables
cp .env.example .env
# Edit .env with your private key and RPC URLs

# Deploy to Sepolia testnet
npm run deploy:testnet
```

## 📝 Contract Details

### 1. TrustScore Contract

Stores immutable trust scores on-chain with AI oracle integration.

**Key Features:**
- Record trust scores with confidence levels
- Store IPFS hashes for detailed metadata
- Dispute resolution mechanism
- User profile management
- Role-based access control (Oracle, Admin)

**Main Functions:**
```solidity
function recordScore(
    address user,
    uint256 value,
    uint256 confidence,
    bytes32 modelHash,
    string memory ipfsHash
) external;

function getLatestScore(address user) external view returns (Score memory);

function disputeScore(address user, uint256 scoreIndex) external;
```

### 2. ProjectEscrow Contract

Manages milestone-based payments with automated release and dispute resolution.

**Key Features:**
- Multi-milestone project support
- Automated payment release
- Dispute arbitration system
- Platform fee collection
- Emergency pause mechanism

**Main Functions:**
```solidity
function createProject(
    address freelancer,
    uint256 deadline,
    bool autoRelease,
    uint256 autoReleaseTime
) external payable returns (uint256);

function addMilestone(
    uint256 projectId,
    uint256 amount,
    string memory description,
    uint256 deadline
) external;

function approveMilestone(uint256 projectId, uint256 milestoneIndex) external;

function raiseDispute(
    uint256 projectId,
    uint256 milestoneIndex,
    string memory reason
) external returns (uint256);
```

### 3. WorkCredentialNFT Contract

Issues non-transferable (soulbound) NFT credentials for work achievements.

**Key Features:**
- Multiple credential types
- ERC-721 compatible
- Non-transferable (soulbound)
- IPFS metadata storage
- Verification system

**Credential Types:**
- ProjectCompletion
- HighQualityWork
- FastDelivery
- ExcellentCommunication
- DisputeFreeRecord
- HighValueProject
- LongTermClient
- TrustMilestone

**Main Functions:**
```solidity
function mintCredential(
    address recipient,
    CredentialType credType,
    uint256 projectId,
    uint256 value,
    string memory projectTitle,
    uint256 trustScore,
    string memory ipfsMetadata,
    string memory tokenURI
) external returns (uint256);

function getUserCredentials(address user) external view returns (uint256[] memory);
```

## 🧪 Testing

```bash
# Run all tests
npm test

# Run specific test file
npx hardhat test test/TrustScore.test.js

# Run with gas reporting
REPORT_GAS=true npm test
```

## 🔐 Security Features

1. **Access Control**
   - Role-based permissions (Admin, Oracle, Arbiter, Minter)
   - Multi-signature support for critical operations

2. **Reentrancy Protection**
   - ReentrancyGuard on all payment functions
   - Check-Effects-Interactions pattern

3. **Pausable**
   - Emergency pause mechanism
   - Admin-only pause/unpause

4. **Input Validation**
   - Comprehensive require statements
   - SafeMath operations (built-in Solidity 0.8+)

## 📊 Gas Optimization

The contracts are optimized for gas efficiency:

- Efficient storage patterns
- Minimal external calls
- Batch operations where possible
- Optimized loops

**Estimated Gas Costs:**
- Record Trust Score: ~150,000 gas
- Create Project: ~200,000 gas
- Mint Credential NFT: ~180,000 gas
- Approve Milestone: ~80,000 gas

## 🔗 Integration with Backend

The deployment script automatically:
1. Deploys all contracts
2. Saves deployment addresses
3. Copies ABIs to backend directory
4. Sets up initial roles

**Integration Files Created:**
- `deployments/[network]-latest.json` - Contract addresses
- `backend/app/blockchain/abis/*.json` - Contract ABIs

## 📡 Events

All contracts emit comprehensive events for off-chain tracking:

```solidity
// TrustScore
event ScoreRecorded(address indexed user, uint256 score, uint256 confidence, bytes32 modelHash, uint256 timestamp);
event ScoreDisputed(address indexed user, uint256 scoreIndex, address disputedBy, uint256 timestamp);

// ProjectEscrow  
event ProjectCreated(uint256 indexed projectId, address indexed client, address indexed freelancer, uint256 totalAmount);
event PaymentReleased(uint256 indexed projectId, uint256 milestoneIndex, uint256 amount, address recipient);

// WorkCredentialNFT
event CredentialMinted(uint256 indexed tokenId, address indexed recipient, CredentialType credType, uint256 projectId, uint256 timestamp);
```

## 🌐 Supported Networks

- **Local**: Hardhat Network (chainId: 1337)
- **Testnet**: Sepolia (chainId: 11155111)
- **Testnet**: Mumbai (Polygon, chainId: 80001)
- **Mainnet**: Ethereum (chainId: 1)
- **Mainnet**: Polygon (chainId: 137)

## 📖 API Documentation

### Environment Variables

```bash
# Required
PRIVATE_KEY=                    # Deployer private key
ETHEREUM_RPC_URL=              # Ethereum RPC endpoint

# Optional
ETHERSCAN_API_KEY=             # For contract verification
POLYGONSCAN_API_KEY=           # For Polygon verification
PLATFORM_WALLET_ADDRESS=       # Platform fee recipient
REPORT_GAS=true                # Enable gas reporting
```

### Deployment Output

After deployment, you'll receive:

```json
{
  "network": "sepolia",
  "deployer": "0x...",
  "timestamp": "2024-01-01T00:00:00.000Z",
  "contracts": {
    "TrustScore": {
      "address": "0x...",
      "roles": {
        "ORACLE_ROLE": "0x...",
        "oracleAddresses": ["0x..."]
      }
    },
    "ProjectEscrow": {
      "address": "0x...",
      "platformWallet": "0x...",
      "platformFeePercent": "250"
    },
    "WorkCredentialNFT": {
      "address": "0x...",
      "roles": {
        "MINTER_ROLE": "0x...",
        "minterAddresses": ["0x..."]
      }
    }
  }
}
```

## 🛠️ Development Workflow

1. **Write/Modify Contracts**
   ```bash
   vim contracts/TrustScore.sol
   ```

2. **Compile**
   ```bash
   npm run compile
   ```

3. **Test**
   ```bash
   npm test
   ```

4. **Deploy Locally**
   ```bash
   npm run node  # Terminal 1
   npm run deploy:local  # Terminal 2
   ```

5. **Deploy to Testnet**
   ```bash
   npm run deploy:testnet
   ```

6. **Verify on Etherscan**
   ```bash
   npm run verify
   ```

## 🚨 Important Notes

1. **Private Keys**: Never commit private keys or .env files
2. **Testing**: Always test on testnet before mainnet deployment
3. **Gas Prices**: Monitor gas prices before deployment
4. **Contract Verification**: Verify contracts on block explorers for transparency
5. **Upgrades**: Contracts are NOT upgradeable for security; new versions require redeployment

## 📞 Support

For issues or questions:
1. Check the main project README
2. Review contract comments and NatSpec documentation
3. Open an issue on GitHub

## 📄 License

MIT License - see LICENSE file for details

---

**Built with ❤️ for the Trust Scoring System**
