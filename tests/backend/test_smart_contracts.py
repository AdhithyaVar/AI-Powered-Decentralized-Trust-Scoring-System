"""
Smart Contracts Tests
Tests for Ethereum smart contract integration
"""

import pytest
from unittest.mock import Mock, patch
from backend.app.smart_contracts.contract_manager import ContractManager
from backend.app.smart_contracts.trust_contract import TrustScoreContract
from backend.app.smart_contracts.payment_contract import PaymentContract
from backend.app.smart_contracts.dispute_contract import DisputeContract


class TestContractManager:
    """Test Contract Manager functionality"""
    
    def test_contract_manager_initialization(self):
        """Test contract manager can be initialized"""
        with patch('backend.app.smart_contracts.contract_manager.Web3'):
            manager = ContractManager(
                provider_url="http://127.0.0.1:8545",
                private_key="0x" + "0" * 64
            )
            assert manager is not None
            assert manager.provider_url == "http://127.0.0.1:8545"
    
    def test_wei_conversion(self):
        """Test ETH/Wei conversions"""
        with patch('backend.app.smart_contracts.contract_manager.Web3') as mock_web3:
            mock_web3.return_value.to_wei.return_value = 1000000000000000000
            mock_web3.return_value.from_wei.return_value = 1.0
            
            manager = ContractManager()
            
            # Test to_wei
            wei = manager.to_wei(1.0, 'ether')
            assert wei > 0
            
            # Test from_wei
            eth = manager.from_wei(1000000000000000000, 'ether')
            assert eth == 1.0


class TestTrustScoreContract:
    """Test Trust Score Contract"""
    
    def test_trust_score_contract_initialization(self):
        """Test trust score contract initialization"""
        with patch('backend.app.smart_contracts.contract_manager.ContractManager'):
            mock_manager = Mock()
            contract = TrustScoreContract(mock_manager)
            assert contract is not None
            assert contract.manager == mock_manager
    
    def test_record_trust_score_validation(self):
        """Test trust score validation"""
        with patch('backend.app.smart_contracts.contract_manager.ContractManager'):
            mock_manager = Mock()
            mock_manager.send_transaction.return_value = {
                'transaction_hash': '0xabc',
                'gas_used': 50000
            }
            
            contract = TrustScoreContract(mock_manager, "0x123")
            contract.contract = Mock()
            
            # Valid score
            result = contract.record_trust_score(
                "0xuser123",
                75,
                "QmHash123"
            )
            assert 'transaction_hash' in result
            
            # Invalid score (>100)
            with pytest.raises(ValueError):
                contract.record_trust_score(
                    "0xuser123",
                    150,
                    "QmHash123"
                )


class TestPaymentContract:
    """Test Payment Contract"""
    
    def test_payment_contract_initialization(self):
        """Test payment contract initialization"""
        with patch('backend.app.smart_contracts.contract_manager.ContractManager'):
            mock_manager = Mock()
            contract = PaymentContract(mock_manager)
            assert contract is not None
    
    def test_create_milestone(self):
        """Test milestone creation"""
        with patch('backend.app.smart_contracts.contract_manager.ContractManager'):
            mock_manager = Mock()
            mock_manager.to_wei.return_value = 1000000000000000000
            mock_manager.send_transaction.return_value = {
                'transaction_hash': '0xmilestone',
                'gas_used': 100000
            }
            
            contract = PaymentContract(mock_manager, "0x456")
            contract.contract = Mock()
            
            result = contract.create_milestone(
                project_id=1,
                freelancer_address="0xfreelancer",
                amount_eth=1.0,
                description="Complete UI",
                deadline_timestamp=1700000000
            )
            
            assert 'transaction_hash' in result


class TestDisputeContract:
    """Test Dispute Contract"""
    
    def test_dispute_contract_initialization(self):
        """Test dispute contract initialization"""
        with patch('backend.app.smart_contracts.contract_manager.ContractManager'):
            mock_manager = Mock()
            contract = DisputeContract(mock_manager)
            assert contract is not None
    
    def test_create_dispute(self):
        """Test dispute creation"""
        with patch('backend.app.smart_contracts.contract_manager.ContractManager'):
            mock_manager = Mock()
            mock_manager.send_transaction.return_value = {
                'transaction_hash': '0xdispute',
                'gas_used': 80000
            }
            
            contract = DisputeContract(mock_manager, "0x789")
            contract.contract = Mock()
            
            result = contract.create_dispute(
                project_id=1,
                milestone_id=1,
                defendant_address="0xdefendant",
                description="Work not delivered",
                evidence="Screenshots attached"
            )
            
            assert 'transaction_hash' in result


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
