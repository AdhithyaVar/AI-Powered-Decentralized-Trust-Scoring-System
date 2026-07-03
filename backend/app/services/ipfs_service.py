"""
IPFS Integration Service
Decentralized storage for trust score metadata and project files
"""

import ipfshttpclient
import json
import hashlib
from typing import Optional, Dict, Any
import os
from datetime import datetime


class IPFSService:
    """Service for interacting with IPFS"""
    
    def __init__(self):
        """Initialize IPFS client"""
        self.client = None
        self.connected = False
        self._connect()
    
    def _connect(self):
        """Connect to IPFS daemon"""
        try:
            # Try to connect to local IPFS daemon
            ipfs_addr = os.getenv("IPFS_ADDR", "/ip4/127.0.0.1/tcp/5001")
            self.client = ipfshttpclient.connect(ipfs_addr)
            self.connected = True
            print(f"✅ Connected to IPFS daemon")
            print(f"   Peer ID: {self.client.id()['ID']}")
        except Exception as e:
            print(f"⚠️  Failed to connect to IPFS: {e}")
            print("   Using fallback mode (data will be stored locally)")
            self.connected = False
    
    def store_trust_score_metadata(
        self,
        user_id: str,
        score: float,
        confidence: float,
        model_version: str,
        features: Dict[str, Any],
        timestamp: Optional[datetime] = None
    ) -> Optional[str]:
        """
        Store trust score metadata on IPFS
        
        Args:
            user_id: User identifier
            score: Trust score value
            confidence: Model confidence
            model_version: ML model version
            features: Feature values used
            timestamp: Score calculation timestamp
            
        Returns:
            IPFS hash (CID)
        """
        if not self.connected:
            return self._store_locally(user_id, "trust_score", {
                'user_id': user_id,
                'score': score,
                'confidence': confidence,
                'model_version': model_version,
                'features': features,
                'timestamp': str(timestamp or datetime.now())
            })
        
        try:
            metadata = {
                'type': 'trust_score',
                'user_id': user_id,
                'score': score,
                'confidence': confidence,
                'model_version': model_version,
                'features': features,
                'timestamp': str(timestamp or datetime.now()),
                'version': '1.0'
            }
            
            # Convert to JSON
            json_data = json.dumps(metadata, indent=2)
            
            # Add to IPFS
            result = self.client.add_json(metadata)
            ipfs_hash = result
            
            print(f"✅ Trust score metadata stored on IPFS: {ipfs_hash}")
            return ipfs_hash
            
        except Exception as e:
            print(f"❌ Error storing on IPFS: {e}")
            return None
    
    def store_project_metadata(
        self,
        project_id: str,
        title: str,
        description: str,
        client_id: str,
        freelancer_id: str,
        amount: float,
        milestones: list,
        files: Optional[list] = None
    ) -> Optional[str]:
        """
        Store project metadata on IPFS
        
        Args:
            project_id: Project identifier
            title: Project title
            description: Project description
            client_id: Client user ID
            freelancer_id: Freelancer user ID
            amount: Project amount
            milestones: List of milestones
            files: Optional file hashes
            
        Returns:
            IPFS hash
        """
        if not self.connected:
            return self._store_locally(project_id, "project", {
                'project_id': project_id,
                'title': title,
                'description': description,
                'client_id': client_id,
                'freelancer_id': freelancer_id,
                'amount': amount,
                'milestones': milestones,
                'files': files
            })
        
        try:
            metadata = {
                'type': 'project',
                'project_id': project_id,
                'title': title,
                'description': description,
                'client_id': client_id,
                'freelancer_id': freelancer_id,
                'amount': amount,
                'milestones': milestones,
                'files': files or [],
                'timestamp': str(datetime.now()),
                'version': '1.0'
            }
            
            result = self.client.add_json(metadata)
            print(f"✅ Project metadata stored on IPFS: {result}")
            return result
            
        except Exception as e:
            print(f"❌ Error storing project metadata: {e}")
            return None
    
    def store_work_credential_metadata(
        self,
        credential_id: str,
        user_id: str,
        credential_type: str,
        project_id: str,
        value: float,
        trust_score: float,
        verification_data: Dict[str, Any]
    ) -> Optional[str]:
        """
        Store work credential NFT metadata on IPFS
        
        Args:
            credential_id: Credential identifier
            user_id: User identifier
            credential_type: Type of credential
            project_id: Associated project
            value: Metric value
            trust_score: User's trust score
            verification_data: Verification details
            
        Returns:
            IPFS hash for NFT metadata
        """
        if not self.connected:
            return self._store_locally(credential_id, "credential", {
                'credential_id': credential_id,
                'user_id': user_id,
                'credential_type': credential_type,
                'project_id': project_id,
                'value': value,
                'trust_score': trust_score,
                'verification_data': verification_data
            })
        
        try:
            # NFT metadata format (ERC-721 compatible)
            metadata = {
                'name': f'{credential_type} Credential',
                'description': f'Work credential for project {project_id}',
                'image': self._generate_credential_image_uri(credential_type),
                'attributes': [
                    {'trait_type': 'Credential Type', 'value': credential_type},
                    {'trait_type': 'Project ID', 'value': project_id},
                    {'trait_type': 'Value', 'value': value},
                    {'trait_type': 'Trust Score', 'value': trust_score},
                    {'trait_type': 'Issued Date', 'value': str(datetime.now())},
                ],
                'properties': {
                    'user_id': user_id,
                    'credential_id': credential_id,
                    'verification_data': verification_data
                }
            }
            
            result = self.client.add_json(metadata)
            print(f"✅ Credential metadata stored on IPFS: {result}")
            return result
            
        except Exception as e:
            print(f"❌ Error storing credential metadata: {e}")
            return None
    
    def retrieve_metadata(self, ipfs_hash: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve metadata from IPFS
        
        Args:
            ipfs_hash: IPFS hash (CID)
            
        Returns:
            Metadata dictionary
        """
        if not self.connected:
            return self._retrieve_locally(ipfs_hash)
        
        try:
            metadata = self.client.get_json(ipfs_hash)
            return metadata
        except Exception as e:
            print(f"❌ Error retrieving from IPFS: {e}")
            return None
    
    def store_file(self, file_path: str) -> Optional[str]:
        """
        Store a file on IPFS
        
        Args:
            file_path: Path to file
            
        Returns:
            IPFS hash
        """
        if not self.connected:
            return None
        
        try:
            result = self.client.add(file_path)
            ipfs_hash = result['Hash']
            print(f"✅ File stored on IPFS: {ipfs_hash}")
            return ipfs_hash
        except Exception as e:
            print(f"❌ Error storing file: {e}")
            return None
    
    def retrieve_file(self, ipfs_hash: str, output_path: str) -> bool:
        """
        Retrieve a file from IPFS
        
        Args:
            ipfs_hash: IPFS hash
            output_path: Where to save the file
            
        Returns:
            Success status
        """
        if not self.connected:
            return False
        
        try:
            self.client.get(ipfs_hash, target=output_path)
            print(f"✅ File retrieved from IPFS: {ipfs_hash}")
            return True
        except Exception as e:
            print(f"❌ Error retrieving file: {e}")
            return False
    
    def pin_content(self, ipfs_hash: str) -> bool:
        """
        Pin content to prevent garbage collection
        
        Args:
            ipfs_hash: Hash to pin
            
        Returns:
            Success status
        """
        if not self.connected:
            return False
        
        try:
            self.client.pin.add(ipfs_hash)
            print(f"✅ Content pinned: {ipfs_hash}")
            return True
        except Exception as e:
            print(f"❌ Error pinning content: {e}")
            return False
    
    def _generate_credential_image_uri(self, credential_type: str) -> str:
        """Generate placeholder image URI for credential"""
        # In production, generate actual badge images
        return f"ipfs://QmPlaceholder{credential_type}"
    
    def _store_locally(
        self,
        identifier: str,
        data_type: str,
        data: Dict[str, Any]
    ) -> str:
        """Fallback: Store data locally and return hash"""
        try:
            # Create local storage directory
            storage_dir = os.path.join(
                os.path.dirname(__file__),
                "..", "..", "ipfs_fallback"
            )
            os.makedirs(storage_dir, exist_ok=True)
            
            # Generate content hash
            content_hash = hashlib.sha256(
                json.dumps(data, sort_keys=True).encode()
            ).hexdigest()[:46]  # Similar to IPFS CID length
            
            # Add Qm prefix (like IPFS)
            ipfs_like_hash = f"Qm{content_hash}"
            
            # Save to file
            file_path = os.path.join(storage_dir, f"{ipfs_like_hash}.json")
            with open(file_path, 'w') as f:
                json.dump(data, f, indent=2)
            
            print(f"✅ Data stored locally (fallback): {ipfs_like_hash}")
            return ipfs_like_hash
            
        except Exception as e:
            print(f"❌ Error in local storage: {e}")
            return f"local_{identifier}"
    
    def _retrieve_locally(self, ipfs_hash: str) -> Optional[Dict[str, Any]]:
        """Fallback: Retrieve locally stored data"""
        try:
            storage_dir = os.path.join(
                os.path.dirname(__file__),
                "..", "..", "ipfs_fallback"
            )
            file_path = os.path.join(storage_dir, f"{ipfs_hash}.json")
            
            if os.path.exists(file_path):
                with open(file_path, 'r') as f:
                    return json.load(f)
            return None
        except Exception as e:
            print(f"❌ Error retrieving locally: {e}")
            return None
    
    def get_gateway_url(self, ipfs_hash: str) -> str:
        """
        Get public gateway URL for IPFS content
        
        Args:
            ipfs_hash: IPFS hash
            
        Returns:
            Gateway URL
        """
        # Use public IPFS gateway
        return f"https://ipfs.io/ipfs/{ipfs_hash}"


# Global instance
ipfs_service = IPFSService()
