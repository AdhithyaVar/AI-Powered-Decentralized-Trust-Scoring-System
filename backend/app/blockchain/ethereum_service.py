"""
Ethereum Smart Contract Integration
Connects backend with deployed smart contracts
"""

from web3 import Web3
from web3.middleware import geth_poa_middleware
from eth_account import Account
import json
import os
from typing import Optional, Dict, Any, List
from datetime import datetime
from sqlalchemy.orm import Session

from ..config import settings


class EthereumService:
    """Service for interacting with Ethereum smart contracts"""
    
    def __init__(self):
        """Initialize Web3 connection and load contracts"""
        self.w3 = None
        self.account = None
        self.contracts = {}
        self._initialize_connection()
        self._load_contracts()
    
    def _initialize_connection(self):
        """Initialize Web3 connection"""
        try:
            rpc_url = os.getenv("ETHEREUM_RPC_URL", "http://localhost:8545")
            self.w3 = Web3(Web3.HTTPProvider(rpc_url))
            
            # Add PoA middleware for testnets
            if "sepolia" in rpc_url.lower() or "mumbai" in rpc_url.lower():
                self.w3.middleware_onion.inject(geth_poa_middleware, layer=0)
            
            if self.w3.is_connected():
                print(f"✅ Connected to Ethereum network")
                print(f"   Chain ID: {self.w3.eth.chain_id}")
                print(f"   Block number: {self.w3.eth.block_number}")
            else:
                print("⚠️  Failed to connect to Ethereum network")
                return
            
            # Load account from private key
            private_key = os.getenv("ETHEREUM_PRIVATE_KEY")
            if private_key:
                self.account = Account.from_key(private_key)
                print(f"   Account: {self.account.address}")
            else:
                print("⚠️  No private key provided")
                
        except Exception as e:
            print(f"❌ Error initializing Ethereum connection: {e}")
    
    def _load_contracts(self):
        """Load smart contract ABIs and addresses"""
        try:
            abi_dir = os.path.join(os.path.dirname(__file__), "abis")
            
            # Load contract addresses from deployment file
            deployment_file = os.path.join(
                os.path.dirname(__file__), "..", "..", "..", 
                "smart-contracts", "deployments", "localhost-latest.json"
            )
            
            if not os.path.exists(deployment_file):
                print("⚠️  No deployment file found. Deploy contracts first.")
                return
            
            with open(deployment_file, 'r') as f:
                deployment_info = json.load(f)
            
            # Load TrustScore contract
            trust_score_abi_file = os.path.join(abi_dir, "TrustScore.json")
            if os.path.exists(trust_score_abi_file):
                with open(trust_score_abi_file, 'r') as f:
                    trust_score_abi = json.load(f)
                
                trust_score_address = deployment_info["contracts"]["TrustScore"]["address"]
                self.contracts['TrustScore'] = self.w3.eth.contract(
                    address=Web3.to_checksum_address(trust_score_address),
                    abi=trust_score_abi
                )
                print(f"✅ Loaded TrustScore contract: {trust_score_address}")
            
            # Load ProjectEscrow contract
            project_escrow_abi_file = os.path.join(abi_dir, "ProjectEscrow.json")
            if os.path.exists(project_escrow_abi_file):
                with open(project_escrow_abi_file, 'r') as f:
                    project_escrow_abi = json.load(f)
                
                project_escrow_address = deployment_info["contracts"]["ProjectEscrow"]["address"]
                self.contracts['ProjectEscrow'] = self.w3.eth.contract(
                    address=Web3.to_checksum_address(project_escrow_address),
                    abi=project_escrow_abi
                )
                print(f"✅ Loaded ProjectEscrow contract: {project_escrow_address}")
            
            # Load WorkCredentialNFT contract
            nft_abi_file = os.path.join(abi_dir, "WorkCredentialNFT.json")
            if os.path.exists(nft_abi_file):
                with open(nft_abi_file, 'r') as f:
                    nft_abi = json.load(f)
                
                nft_address = deployment_info["contracts"]["WorkCredentialNFT"]["address"]
                self.contracts['WorkCredentialNFT'] = self.w3.eth.contract(
                    address=Web3.to_checksum_address(nft_address),
                    abi=nft_abi
                )
                print(f"✅ Loaded WorkCredentialNFT contract: {nft_address}")
                
        except Exception as e:
            print(f"❌ Error loading contracts: {e}")
    
    def record_trust_score_onchain(
        self,
        user_address: str,
        score: int,
        confidence: int,
        model_hash: str,
        ipfs_hash: str = ""
    ) -> Optional[str]:
        """
        Record trust score on blockchain
        
        Args:
            user_address: User's Ethereum address
            score: Trust score (0-100)
            confidence: Model confidence (0-100)
            model_hash: Hash of ML model version
            ipfs_hash: IPFS hash for detailed data
            
        Returns:
            Transaction hash if successful
        """
        try:
            if not self.w3 or not self.account:
                print("⚠️  Ethereum not initialized")
                return None
            
            contract = self.contracts.get('TrustScore')
            if not contract:
                print("⚠️  TrustScore contract not loaded")
                return None
            
            # Convert model hash to bytes32
            model_hash_bytes = Web3.keccak(text=model_hash)
            
            # Build transaction
            nonce = self.w3.eth.get_transaction_count(self.account.address)
            
            tx = contract.functions.recordScore(
                Web3.to_checksum_address(user_address),
                score,
                confidence,
                model_hash_bytes,
                ipfs_hash
            ).build_transaction({
                'from': self.account.address,
                'nonce': nonce,
                'gas': 300000,
                'gasPrice': self.w3.eth.gas_price
            })
            
            # Sign and send transaction
            signed_tx = self.account.sign_transaction(tx)
            tx_hash = self.w3.eth.send_raw_transaction(signed_tx.rawTransaction)
            
            print(f"✅ Trust score recorded on-chain: {tx_hash.hex()}")
            return tx_hash.hex()
            
        except Exception as e:
            print(f"❌ Error recording trust score: {e}")
            return None
    
    def get_onchain_trust_score(self, user_address: str) -> Optional[Dict[str, Any]]:
        """
        Get latest trust score from blockchain
        
        Args:
            user_address: User's Ethereum address
            
        Returns:
            Trust score data
        """
        try:
            contract = self.contracts.get('TrustScore')
            if not contract:
                return None
            
            score_data = contract.functions.getLatestScore(
                Web3.to_checksum_address(user_address)
            ).call()
            
            return {
                'value': score_data[0],
                'timestamp': score_data[1],
                'confidence': score_data[2],
                'model_hash': score_data[3].hex(),
                'ipfs_hash': score_data[4],
                'disputed': score_data[5]
            }
            
        except Exception as e:
            print(f"❌ Error getting trust score: {e}")
            return None
    
    def create_escrow_project(
        self,
        freelancer_address: str,
        amount_wei: int,
        deadline: int,
        auto_release: bool = True,
        auto_release_hours: int = 48
    ) -> Optional[tuple]:
        """
        Create new escrow project
        
        Args:
            freelancer_address: Freelancer's Ethereum address
            amount_wei: Project amount in Wei
            deadline: Unix timestamp deadline
            auto_release: Enable auto-release
            auto_release_hours: Hours after completion to auto-release
            
        Returns:
            (project_id, transaction_hash)
        """
        try:
            contract = self.contracts.get('ProjectEscrow')
            if not contract:
                return None
            
            nonce = self.w3.eth.get_transaction_count(self.account.address)
            
            tx = contract.functions.createProject(
                Web3.to_checksum_address(freelancer_address),
                deadline,
                auto_release,
                auto_release_hours
            ).build_transaction({
                'from': self.account.address,
                'value': amount_wei,
                'nonce': nonce,
                'gas': 500000,
                'gasPrice': self.w3.eth.gas_price
            })
            
            signed_tx = self.account.sign_transaction(tx)
            tx_hash = self.w3.eth.send_raw_transaction(signed_tx.rawTransaction)
            
            # Wait for receipt to get project ID
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
            
            # Parse logs to get project ID
            logs = contract.events.ProjectCreated().process_receipt(receipt)
            if logs:
                project_id = logs[0]['args']['projectId']
                print(f"✅ Escrow project created: ID={project_id}, TX={tx_hash.hex()}")
                return (project_id, tx_hash.hex())
            
            return None
            
        except Exception as e:
            print(f"❌ Error creating escrow project: {e}")
            return None
    
    def mint_work_credential(
        self,
        recipient_address: str,
        credential_type: int,
        project_id: int,
        value: int,
        project_title: str,
        trust_score: int,
        ipfs_metadata: str,
        token_uri: str
    ) -> Optional[tuple]:
        """
        Mint work credential NFT
        
        Args:
            recipient_address: Recipient's Ethereum address
            credential_type: Type of credential (0-7)
            project_id: Associated project ID
            value: Metric value
            project_title: Project title
            trust_score: User's trust score
            ipfs_metadata: IPFS metadata hash
            token_uri: Token URI for NFT
            
        Returns:
            (token_id, transaction_hash)
        """
        try:
            contract = self.contracts.get('WorkCredentialNFT')
            if not contract:
                return None
            
            nonce = self.w3.eth.get_transaction_count(self.account.address)
            
            tx = contract.functions.mintCredential(
                Web3.to_checksum_address(recipient_address),
                credential_type,
                project_id,
                value,
                project_title,
                trust_score,
                ipfs_metadata,
                token_uri
            ).build_transaction({
                'from': self.account.address,
                'nonce': nonce,
                'gas': 500000,
                'gasPrice': self.w3.eth.gas_price
            })
            
            signed_tx = self.account.sign_transaction(tx)
            tx_hash = self.w3.eth.send_raw_transaction(signed_tx.rawTransaction)
            
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
            
            logs = contract.events.CredentialMinted().process_receipt(receipt)
            if logs:
                token_id = logs[0]['args']['tokenId']
                print(f"✅ Work credential minted: Token ID={token_id}, TX={tx_hash.hex()}")
                return (token_id, tx_hash.hex())
            
            return None
            
        except Exception as e:
            print(f"❌ Error minting credential: {e}")
            return None
    
    def get_user_credentials(self, user_address: str) -> List[int]:
        """Get all credential token IDs for a user"""
        try:
            contract = self.contracts.get('WorkCredentialNFT')
            if not contract:
                return []
            
            token_ids = contract.functions.getUserCredentials(
                Web3.to_checksum_address(user_address)
            ).call()
            
            return list(token_ids)
            
        except Exception as e:
            print(f"❌ Error getting credentials: {e}")
            return []


# Global instance
ethereum_service = EthereumService()
