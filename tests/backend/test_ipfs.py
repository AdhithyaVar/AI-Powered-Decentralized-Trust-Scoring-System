"""
IPFS Storage Tests
Tests for IPFS integration and storage management
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from backend.app.ipfs.ipfs_client import IPFSClient
from backend.app.ipfs.storage_manager import StorageManager


class TestIPFSClient:
    """Test IPFS Client functionality"""
    
    @patch('backend.app.ipfs.ipfs_client.ipfshttpclient')
    def test_ipfs_client_initialization(self, mock_ipfs):
        """Test IPFS client can connect"""
        mock_client = Mock()
        mock_client.version.return_value = {'Version': '0.18.0'}
        mock_ipfs.connect.return_value = mock_client
        
        client = IPFSClient()
        assert client.is_connected is True
    
    @patch('backend.app.ipfs.ipfs_client.ipfshttpclient')
    def test_add_text_to_ipfs(self, mock_ipfs):
        """Test adding text content to IPFS"""
        mock_client = Mock()
        mock_client.version.return_value = {'Version': '0.18.0'}
        mock_client.add_str.return_value = 'QmHash123'
        mock_ipfs.connect.return_value = mock_client
        
        client = IPFSClient()
        result = client.add_text("Hello IPFS")
        
        assert result['hash'] == 'QmHash123'
        assert result['type'] == 'text'
        assert result['size'] > 0
    
    @patch('backend.app.ipfs.ipfs_client.ipfshttpclient')
    def test_add_json_to_ipfs(self, mock_ipfs):
        """Test adding JSON data to IPFS"""
        mock_client = Mock()
        mock_client.version.return_value = {'Version': '0.18.0'}
        mock_client.add_str.return_value = 'QmJsonHash'
        mock_ipfs.connect.return_value = mock_client
        
        client = IPFSClient()
        data = {'trust_score': 85, 'user_id': 1}
        result = client.add_json(data)
        
        assert result['hash'] == 'QmJsonHash'
        assert result['type'] == 'json'
    
    @patch('backend.app.ipfs.ipfs_client.ipfshttpclient')
    def test_get_text_from_ipfs(self, mock_ipfs):
        """Test retrieving text from IPFS"""
        mock_client = Mock()
        mock_client.version.return_value = {'Version': '0.18.0'}
        mock_client.cat.return_value = b'Hello IPFS'
        mock_ipfs.connect.return_value = mock_client
        
        client = IPFSClient()
        text = client.get_text('QmHash123')
        
        assert text == 'Hello IPFS'
    
    @patch('backend.app.ipfs.ipfs_client.ipfshttpclient')
    def test_get_json_from_ipfs(self, mock_ipfs):
        """Test retrieving JSON from IPFS"""
        mock_client = Mock()
        mock_client.version.return_value = {'Version': '0.18.0'}
        mock_client.cat.return_value = b'{"trust_score": 85}'
        mock_ipfs.connect.return_value = mock_client
        
        client = IPFSClient()
        data = client.get_json('QmJsonHash')
        
        assert data['trust_score'] == 85
    
    @patch('backend.app.ipfs.ipfs_client.ipfshttpclient')
    def test_pin_content(self, mock_ipfs):
        """Test pinning content"""
        mock_client = Mock()
        mock_client.version.return_value = {'Version': '0.18.0'}
        mock_client.pin.add.return_value = {'Pins': ['QmHash123']}
        mock_ipfs.connect.return_value = mock_client
        
        client = IPFSClient()
        result = client.pin('QmHash123')
        
        assert 'pinned' in result
        assert result['hash'] == 'QmHash123'
    
    @patch('backend.app.ipfs.ipfs_client.ipfshttpclient')
    def test_is_pinned(self, mock_ipfs):
        """Test checking if content is pinned"""
        mock_client = Mock()
        mock_client.version.return_value = {'Version': '0.18.0'}
        mock_client.pin.ls.return_value = {
            'Keys': {'QmHash123': {}, 'QmHash456': {}}
        }
        mock_ipfs.connect.return_value = mock_client
        
        client = IPFSClient()
        
        assert client.is_pinned('QmHash123') is True
        assert client.is_pinned('QmHash789') is False
    
    def test_compute_hash(self):
        """Test local hash computation"""
        with patch('backend.app.ipfs.ipfs_client.ipfshttpclient'):
            client = IPFSClient()
            client.is_connected = False  # Don't need connection for hashing
            
            content = "Test content"
            hash1 = client.compute_hash(content)
            hash2 = client.compute_hash(content)
            
            # Same content should produce same hash
            assert hash1 == hash2
            assert len(hash1) == 64  # SHA256


class TestStorageManager:
    """Test Storage Manager"""
    
    @patch('backend.app.ipfs.storage_manager.IPFSClient')
    def test_storage_manager_initialization(self, mock_ipfs):
        """Test storage manager initialization"""
        mock_db = Mock()
        mock_client = Mock()
        
        manager = StorageManager(mock_db, mock_client)
        assert manager.db == mock_db
        assert manager.ipfs == mock_client
    
    @patch('backend.app.ipfs.storage_manager.IPFSClient')
    def test_store_trust_score_data(self, mock_ipfs):
        """Test storing trust score data"""
        mock_db = Mock()
        mock_client = Mock()
        mock_client.add_json.return_value = {
            'hash': 'QmTrustScore',
            'size': 500
        }
        mock_client.pin = Mock()
        
        # Mock trust score query
        mock_trust_score = Mock()
        mock_trust_score.id = 1
        mock_trust_score.user_id = 1
        mock_trust_score.score = 85.0
        mock_trust_score.confidence = 0.92
        mock_trust_score.factors = {'quality': 0.9}
        mock_trust_score.calculated_at = MagicMock()
        
        mock_db.query.return_value.filter.return_value.first.return_value = mock_trust_score
        
        manager = StorageManager(mock_db, mock_client)
        result = manager.store_trust_score_data(
            trust_score_id=1,
            additional_data={'metadata': 'test'}
        )
        
        assert result['ipfs_hash'] == 'QmTrustScore'
        assert result['trust_score_id'] == 1
    
    @patch('backend.app.ipfs.storage_manager.IPFSClient')
    def test_retrieve_trust_score_data(self, mock_ipfs):
        """Test retrieving trust score data"""
        mock_db = Mock()
        mock_client = Mock()
        mock_client.get_json.return_value = {
            'trust_score_id': 1,
            'user_id': 1,
            'score': 85.0,
            'timestamp': '2024-01-01T00:00:00'
        }
        
        manager = StorageManager(mock_db, mock_client)
        data = manager.retrieve_trust_score_data('QmTrustScore')
        
        assert data['trust_score_id'] == 1
        assert data['score'] == 85.0
    
    @patch('backend.app.ipfs.storage_manager.IPFSClient')
    def test_store_project_evidence(self, mock_ipfs):
        """Test storing project evidence"""
        mock_db = Mock()
        mock_client = Mock()
        mock_client.add_json.return_value = {
            'hash': 'QmEvidence',
            'size': 300
        }
        mock_client.pin = Mock()
        
        manager = StorageManager(mock_db, mock_client)
        result = manager.store_project_evidence(
            project_id=1,
            evidence_type='completion',
            evidence_data={'screenshots': ['url1', 'url2']}
        )
        
        assert result['ipfs_hash'] == 'QmEvidence'
        assert result['evidence_type'] == 'completion'
    
    @patch('backend.app.ipfs.storage_manager.IPFSClient')
    def test_verify_integrity(self, mock_ipfs):
        """Test data integrity verification"""
        mock_db = Mock()
        mock_client = Mock()
        mock_client.get_json.return_value = {
            'trust_score_id': 1,
            'user_id': 1,
            'score': 85.0,
            'timestamp': '2024-01-01T00:00:00'
        }
        
        manager = StorageManager(mock_db, mock_client)
        
        expected_data = {
            'trust_score_id': 1,
            'user_id': 1,
            'score': 85.0
        }
        
        is_valid = manager.verify_integrity('QmHash', expected_data)
        assert is_valid is True
    
    @patch('backend.app.ipfs.storage_manager.IPFSClient')
    def test_get_storage_stats(self, mock_ipfs):
        """Test getting storage statistics"""
        mock_db = Mock()
        mock_client = Mock()
        mock_client.get_stats.return_value = {
            'connected': True,
            'repo_size': 1024000,
            'num_objects': 100
        }
        
        manager = StorageManager(mock_db, mock_client)
        manager.cache = {'QmHash1': {}, 'QmHash2': {}}
        
        stats = manager.get_storage_stats()
        
        assert stats['ipfs']['connected'] is True
        assert stats['cache_size'] == 2
    
    @patch('backend.app.ipfs.storage_manager.IPFSClient')
    def test_clear_cache(self, mock_ipfs):
        """Test clearing cache"""
        mock_db = Mock()
        mock_client = Mock()
        
        manager = StorageManager(mock_db, mock_client)
        manager.cache = {'QmHash1': {}, 'QmHash2': {}}
        
        assert len(manager.cache) == 2
        
        manager.clear_cache()
        
        assert len(manager.cache) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
