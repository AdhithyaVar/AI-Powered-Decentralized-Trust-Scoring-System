"""
Configuration Settings
Loads environment variables and application settings
"""

from pydantic_settings import BaseSettings
from typing import List
import os


class Settings(BaseSettings):
    """Application settings"""
    
    # Application
    APP_NAME: str = "Trust Scoring System"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = True
    ENVIRONMENT: str = "development"
    
    # Database
    DATABASE_URL: str = "postgresql://postgres:password@localhost:5432/trust_scoring_db"
    
    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # CORS
    ALLOWED_ORIGINS: str = "http://localhost:5173,http://localhost:3000,http://localhost,http://localhost:80"
    
    @property
    def get_allowed_origins(self) -> List[str]:
        """Parse ALLOWED_ORIGINS string into list"""
        if isinstance(self.ALLOWED_ORIGINS, str):
            return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",")]
        return self.ALLOWED_ORIGINS
    
    # ML Models
    MODELS_PATH: str = "./trained_models"
    
    # Blockchain
    BLOCKCHAIN_DIFFICULTY: int = 4
    MINING_REWARD: float = 0.0
    
    # Web3 / Ethereum
    WEB3_PROVIDER_URL: str = "http://127.0.0.1:8545"  # Ganache default
    WEB3_PRIVATE_KEY: str = ""  # Set in .env
    TRUST_CONTRACT_ADDRESS: str = ""  # Deployed contract address
    PAYMENT_CONTRACT_ADDRESS: str = ""
    DISPUTE_CONTRACT_ADDRESS: str = ""
    
    # IPFS
    IPFS_HOST: str = "127.0.0.1"
    IPFS_PORT: int = 5001
    IPFS_GATEWAY: str = "https://ipfs.io"
    USE_PUBLIC_GATEWAY: bool = True
    
    # Privacy
    ENABLE_ZERO_KNOWLEDGE: bool = True
    ENABLE_HOMOMORPHIC_ENCRYPTION: bool = True
    ENABLE_FEDERATED_LEARNING: bool = True

    # ----------------------------------------------------------------
    # Gap 1 Fix — Decentralized edge database directory
    # ----------------------------------------------------------------
    EDGE_DB_BASE_DIR: str = "./edge_data"
    # When True, PostgreSQL stores ONLY metadata hashes — no raw features
    DECENTRALIZED_MODE: bool = True

    # ----------------------------------------------------------------
    # Gap 2 + Gap 5 Fix — Trust formula weight coefficients
    # Tu(t) = α·P + β·C − γ·D − δ·U
    # ----------------------------------------------------------------
    TRUST_WEIGHT_ALPHA: float = 0.30   # Performance (delivery + quality)
    TRUST_WEIGHT_BETA:  float = 0.25   # Communication reliability
    TRUST_WEIGHT_GAMMA: float = 0.25   # Dispute impact
    TRUST_WEIGHT_DELTA: float = 0.20   # Uncertainty
    TRUST_WEIGHT_PRESET: str = ""      # e.g. "quality_first"; overrides above

    # ----------------------------------------------------------------
    # Gap 4 Fix — Flower FL configuration
    # ----------------------------------------------------------------
    FL_STRATEGY: str = "FedAvg"        # FedAvg | FedProx | FedYogi
    FL_MIN_FIT_CLIENTS: int = 2
    FL_MIN_EVALUATE_CLIENTS: int = 2
    FL_MIN_AVAILABLE_CLIENTS: int = 2
    FL_NUM_ROUNDS: int = 3

    # ----------------------------------------------------------------
    # Gap 6 Fix — Extended ensemble
    # ----------------------------------------------------------------
    USE_EXTENDED_ENSEMBLE: bool = True  # Enables XGBoost + LightGBM
    
    # DAO Governance
    DAO_CONTRACT_ADDRESS: str = ""
    GOVERNANCE_TOKEN_ADDRESS: str = ""
    
    # NFT Credentials
    NFT_CONTRACT_ADDRESS: str = ""
    NFT_METADATA_BASE_URI: str = "ipfs://"
    
    # Logging
    LOG_LEVEL: str = "INFO"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Initialize settings
settings = Settings()
