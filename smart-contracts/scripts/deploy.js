const hre = require("hardhat");
const fs = require("fs");
const path = require("path");

async function main() {
  console.log("🚀 Deploying Smart Contracts...\n");

  const [deployer] = await hre.ethers.getSigners();
  console.log("Deploying contracts with account:", deployer.address);
  console.log("Account balance:", (await hre.ethers.provider.getBalance(deployer.address)).toString());
  console.log();

  // Deploy TrustScore Contract
  console.log("📊 Deploying TrustScore contract...");
  const TrustScore = await hre.ethers.getContractFactory("TrustScore");
  const trustScore = await TrustScore.deploy();
  await trustScore.waitForDeployment();
  const trustScoreAddress = await trustScore.getAddress();
  console.log("✅ TrustScore deployed to:", trustScoreAddress);
  console.log();

  // Deploy ProjectEscrow Contract
  console.log("💰 Deploying ProjectEscrow contract...");
  const platformWallet = deployer.address; // Use deployer as platform wallet for now
  const ProjectEscrow = await hre.ethers.getContractFactory("ProjectEscrow");
  const projectEscrow = await ProjectEscrow.deploy(platformWallet);
  await projectEscrow.waitForDeployment();
  const projectEscrowAddress = await projectEscrow.getAddress();
  console.log("✅ ProjectEscrow deployed to:", projectEscrowAddress);
  console.log("   Platform Wallet:", platformWallet);
  console.log();

  // Deploy WorkCredentialNFT Contract
  console.log("🎖️  Deploying WorkCredentialNFT contract...");
  const WorkCredentialNFT = await hre.ethers.getContractFactory("WorkCredentialNFT");
  const workCredentialNFT = await WorkCredentialNFT.deploy();
  await workCredentialNFT.waitForDeployment();
  const workCredentialNFTAddress = await workCredentialNFT.getAddress();
  console.log("✅ WorkCredentialNFT deployed to:", workCredentialNFTAddress);
  console.log();

  // Grant roles
  console.log("🔐 Setting up roles...");
  
  // Grant oracle role to deployer for TrustScore
  const ORACLE_ROLE = await trustScore.ORACLE_ROLE();
  await trustScore.grantRole(ORACLE_ROLE, deployer.address);
  console.log("✅ Granted ORACLE_ROLE to deployer for TrustScore");

  // Grant arbiter role to deployer for ProjectEscrow
  const ARBITER_ROLE = await projectEscrow.ARBITER_ROLE();
  await projectEscrow.grantRole(ARBITER_ROLE, deployer.address);
  console.log("✅ Granted ARBITER_ROLE to deployer for ProjectEscrow");

  // Grant minter role to deployer for WorkCredentialNFT
  const MINTER_ROLE = await workCredentialNFT.MINTER_ROLE();
  await workCredentialNFT.grantRole(MINTER_ROLE, deployer.address);
  console.log("✅ Granted MINTER_ROLE to deployer for WorkCredentialNFT");
  console.log();

  // Save deployment info
  const deploymentInfo = {
    network: hre.network.name,
    deployer: deployer.address,
    timestamp: new Date().toISOString(),
    contracts: {
      TrustScore: {
        address: trustScoreAddress,
        roles: {
          ORACLE_ROLE: ORACLE_ROLE,
          oracleAddresses: [deployer.address]
        }
      },
      ProjectEscrow: {
        address: projectEscrowAddress,
        platformWallet: platformWallet,
        platformFeePercent: "250", // 2.5%
        roles: {
          ARBITER_ROLE: ARBITER_ROLE,
          arbiterAddresses: [deployer.address]
        }
      },
      WorkCredentialNFT: {
        address: workCredentialNFTAddress,
        roles: {
          MINTER_ROLE: MINTER_ROLE,
          minterAddresses: [deployer.address]
        }
      }
    }
  };

  // Save to file
  const deploymentsDir = path.join(__dirname, "..", "deployments");
  if (!fs.existsSync(deploymentsDir)) {
    fs.mkdirSync(deploymentsDir);
  }

  const filename = `${hre.network.name}-${Date.now()}.json`;
  const filepath = path.join(deploymentsDir, filename);
  fs.writeFileSync(filepath, JSON.stringify(deploymentInfo, null, 2));
  
  // Also save as latest
  const latestFilepath = path.join(deploymentsDir, `${hre.network.name}-latest.json`);
  fs.writeFileSync(latestFilepath, JSON.stringify(deploymentInfo, null, 2));

  console.log("📄 Deployment info saved to:");
  console.log("   ", filepath);
  console.log("   ", latestFilepath);
  console.log();

  // Save ABIs for backend integration
  const abisDir = path.join(__dirname, "..", "..", "backend", "app", "blockchain", "abis");
  if (!fs.existsSync(abisDir)) {
    fs.mkdirSync(abisDir, { recursive: true });
  }

  // Copy ABI files
  const artifactsDir = path.join(__dirname, "..", "artifacts", "contracts");
  
  const contracts = [
    { name: "TrustScore", file: "TrustScore.sol" },
    { name: "ProjectEscrow", file: "ProjectEscrow.sol" },
    { name: "WorkCredentialNFT", file: "WorkCredentialNFT.sol" }
  ];

  for (const contract of contracts) {
    const artifactPath = path.join(artifactsDir, contract.file, `${contract.name}.json`);
    if (fs.existsSync(artifactPath)) {
      const artifact = JSON.parse(fs.readFileSync(artifactPath, "utf8"));
      const abiPath = path.join(abisDir, `${contract.name}.json`);
      fs.writeFileSync(abiPath, JSON.stringify(artifact.abi, null, 2));
      console.log(`✅ Saved ${contract.name} ABI to backend`);
    }
  }
  console.log();

  // Print summary
  console.log("=" .repeat(60));
  console.log("🎉 DEPLOYMENT COMPLETE!");
  console.log("=" .repeat(60));
  console.log();
  console.log("📋 Contract Addresses:");
  console.log("   TrustScore:          ", trustScoreAddress);
  console.log("   ProjectEscrow:       ", projectEscrowAddress);
  console.log("   WorkCredentialNFT:   ", workCredentialNFTAddress);
  console.log();
  console.log("🔗 Add these addresses to your .env file:");
  console.log();
  console.log(`TRUST_SCORE_CONTRACT_ADDRESS=${trustScoreAddress}`);
  console.log(`PROJECT_ESCROW_CONTRACT_ADDRESS=${projectEscrowAddress}`);
  console.log(`WORK_CREDENTIAL_NFT_CONTRACT_ADDRESS=${workCredentialNFTAddress}`);
  console.log();
  console.log("=" .repeat(60));

  // Verify on Etherscan if not local
  if (hre.network.name !== "hardhat" && hre.network.name !== "localhost") {
    console.log();
    console.log("⏳ Waiting for block confirmations...");
    await trustScore.deploymentTransaction().wait(6);
    
    console.log("🔍 Verifying contracts on Etherscan...");
    try {
      await hre.run("verify:verify", {
        address: trustScoreAddress,
        constructorArguments: [],
      });
      console.log("✅ TrustScore verified");
    } catch (error) {
      console.log("⚠️  TrustScore verification failed:", error.message);
    }

    try {
      await hre.run("verify:verify", {
        address: projectEscrowAddress,
        constructorArguments: [platformWallet],
      });
      console.log("✅ ProjectEscrow verified");
    } catch (error) {
      console.log("⚠️  ProjectEscrow verification failed:", error.message);
    }

    try {
      await hre.run("verify:verify", {
        address: workCredentialNFTAddress,
        constructorArguments: [],
      });
      console.log("✅ WorkCredentialNFT verified");
    } catch (error) {
      console.log("⚠️  WorkCredentialNFT verification failed:", error.message);
    }
  }
}

main()
  .then(() => process.exit(0))
  .catch((error) => {
    console.error(error);
    process.exit(1);
  });
