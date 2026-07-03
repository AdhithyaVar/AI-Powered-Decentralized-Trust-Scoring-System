"""
IPFS Client
Handles file uploads and retrieval from IPFS
"""

import ipfshttpclient
import json
from typing import Dict, Any, Optional, Union
from pathlib import Path
import hashlib


class IPFSClient:
    """
    IPFS client for decentralized storage
    Optimized for trust scoring system data
    """
    
    def __init__(self, 
                 ipfs_addr: str = '/ip4/127.0.0.1/tcp/5001',
                 use_public_gateway: bool = False):
        """
        Initialize IPFS client
        
        Args:
            ipfs_addr: IPFS API address
            use_public_gateway: Use public gateway if local node unavailable
        """
        self.ipfs_addr = ipfs_addr
        self.use_public_gateway = use_public_gateway
        self.client = None
        self.is_connected = False
        
        self._connect()
    
    def _connect(self):
        """Connect to IPFS node"""
        try:
            self.client = ipfshttpclient.connect(self.ipfs_addr)
            self.is_connected = True
            print(f"✅ Connected to IPFS at {self.ipfs_addr}")
            
            # Test connection
            version = self.client.version()
            print(f"📦 IPFS Version: {version['Version']}")
            
        except Exception as e:
            print(f"⚠️  Could not connect to local IPFS node: {e}")
            if self.use_public_gateway:
                print("   Will use public gateway for retrieval")
                self.is_connected = False
            else:
                raise ConnectionError(f"IPFS connection failed: {e}")
    
    def add_text(self, content: str) -> Dict[str, str]:
        """
        Add text content to IPFS
        
        Args:
            content: Text content to upload
            
        Returns:
            Dictionary with IPFS hash and size
        """
        if not self.is_connected:
            raise ConnectionError("Not connected to IPFS")
        
        try:
            result = self.client.add_str(content)
            
            return {
                'hash': result,
                'size': len(content.encode('utf-8')),
                'type': 'text'
            }
        except Exception as e:
            raise RuntimeError(f"Failed to add text to IPFS: {e}")
    
    def add_json(self, data: Dict[Any, Any]) -> Dict[str, str]:
        """
        Add JSON data to IPFS
        
        Args:
            data: Dictionary to store as JSON
            
        Returns:
            Dictionary with IPFS hash and size
        """
        if not self.is_connected:
            raise ConnectionError("Not connected to IPFS")
        
        try:
            json_str = json.dumps(data, indent=2, sort_keys=True)
            result = self.client.add_str(json_str)
            
            return {
                'hash': result,
                'size': len(json_str.encode('utf-8')),
                'type': 'json'
            }
        except Exception as e:
            raise RuntimeError(f"Failed to add JSON to IPFS: {e}")
    
    def add_file(self, file_path: Union[str, Path]) -> Dict[str, str]:
        """
        Add file to IPFS
        
        Args:
            file_path: Path to file
            
        Returns:
            Dictionary with IPFS hash, name, and size
        """
        if not self.is_connected:
            raise ConnectionError("Not connected to IPFS")
        
        try:
            file_path = Path(file_path)
            
            if not file_path.exists():
                raise FileNotFoundError(f"File not found: {file_path}")
            
            result = self.client.add(str(file_path))
            
            return {
                'hash': result['Hash'],
                'name': result['Name'],
                'size': result['Size'],
                'type': 'file'
            }
        except Exception as e:
            raise RuntimeError(f"Failed to add file to IPFS: {e}")
    
    def get_text(self, ipfs_hash: str) -> str:
        """
        Retrieve text content from IPFS
        
        Args:
            ipfs_hash: IPFS content hash
            
        Returns:
            Text content
        """
        if not self.is_connected:
            if self.use_public_gateway:
                return self._get_from_gateway(ipfs_hash)
            raise ConnectionError("Not connected to IPFS")
        
        try:
            content = self.client.cat(ipfs_hash)
            return content.decode('utf-8')
        except Exception as e:
            raise RuntimeError(f"Failed to get content from IPFS: {e}")
    
    def get_json(self, ipfs_hash: str) -> Dict[Any, Any]:
        """
        Retrieve JSON data from IPFS
        
        Args:
            ipfs_hash: IPFS content hash
            
        Returns:
            Parsed JSON data
        """
        text = self.get_text(ipfs_hash)
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON content: {e}")
    
    def get_file(self, ipfs_hash: str, output_path: Union[str, Path]) -> Path:
        """
        Download file from IPFS
        
        Args:
            ipfs_hash: IPFS content hash
            output_path: Path to save file
            
        Returns:
            Path to downloaded file
        """
        if not self.is_connected:
            raise ConnectionError("Not connected to IPFS")
        
        try:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            self.client.get(ipfs_hash, target=str(output_path.parent))
            
            return output_path
        except Exception as e:
            raise RuntimeError(f"Failed to download file from IPFS: {e}")
    
    def pin(self, ipfs_hash: str) -> Dict[str, Any]:
        """
        Pin content to ensure it stays available
        
        Args:
            ipfs_hash: IPFS content hash
            
        Returns:
            Pin result
        """
        if not self.is_connected:
            raise ConnectionError("Not connected to IPFS")
        
        try:
            result = self.client.pin.add(ipfs_hash)
            return {'pinned': result['Pins'], 'hash': ipfs_hash}
        except Exception as e:
            raise RuntimeError(f"Failed to pin content: {e}")
    
    def unpin(self, ipfs_hash: str) -> Dict[str, Any]:
        """
        Unpin content
        
        Args:
            ipfs_hash: IPFS content hash
            
        Returns:
            Unpin result
        """
        if not self.is_connected:
            raise ConnectionError("Not connected to IPFS")
        
        try:
            result = self.client.pin.rm(ipfs_hash)
            return {'unpinned': result['Pins'], 'hash': ipfs_hash}
        except Exception as e:
            raise RuntimeError(f"Failed to unpin content: {e}")
    
    def is_pinned(self, ipfs_hash: str) -> bool:
        """
        Check if content is pinned
        
        Args:
            ipfs_hash: IPFS content hash
            
        Returns:
            True if pinned, False otherwise
        """
        if not self.is_connected:
            return False
        
        try:
            pins = list(self.client.pin.ls(type='all')['Keys'].keys())
            return ipfs_hash in pins
        except:
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get IPFS node statistics
        
        Returns:
            Node statistics
        """
        if not self.is_connected:
            return {'connected': False}
        
        try:
            stats = self.client.repo.stat()
            return {
                'connected': True,
                'repo_size': stats['RepoSize'],
                'storage_max': stats['StorageMax'],
                'num_objects': stats['NumObjects']
            }
        except Exception as e:
            return {'connected': False, 'error': str(e)}
    
    def compute_hash(self, content: Union[str, bytes]) -> str:
        """
        Compute hash without uploading (for verification)
        
        Args:
            content: Content to hash
            
        Returns:
            SHA256 hash (not IPFS hash, for local verification)
        """
        if isinstance(content, str):
            content = content.encode('utf-8')
        
        return hashlib.sha256(content).hexdigest()
    
    def _get_from_gateway(self, ipfs_hash: str) -> str:
        """
        Fallback: Get content from public IPFS gateway
        
        Args:
            ipfs_hash: IPFS content hash
            
        Returns:
            Content as string
        """
        import requests
        
        gateways = [
            f"https://ipfs.io/ipfs/{ipfs_hash}",
            f"https://cloudflare-ipfs.com/ipfs/{ipfs_hash}",
            f"https://gateway.pinata.cloud/ipfs/{ipfs_hash}"
        ]
        
        for gateway in gateways:
            try:
                response = requests.get(gateway, timeout=10)
                if response.status_code == 200:
                    return response.text
            except:
                continue
        
        raise RuntimeError(f"Could not retrieve content from any gateway")
    
    def close(self):
        """Close IPFS connection"""
        if self.client and self.is_connected:
            self.client.close()
            print("🔌 IPFS connection closed")
