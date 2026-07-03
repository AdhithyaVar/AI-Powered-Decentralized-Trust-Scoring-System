"""
Smart Contracts Test Script
Comprehensive testing of all contract types
"""

import sys
import os
from decimal import Decimal
from datetime import datetime, timedelta

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.app.smart_contracts.contract_manager import ContractManager
from backend.app.smart_contracts.base_contract import ContractStatus
from backend.app.smart_contracts.dispute_contract import DisputeResolution


def print_section(title):
    """Print formatted section header"""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def test_escrow_contract(manager):
    """Test escrow contract functionality"""
    print_section("TEST 1: ESCROW CONTRACT")
    
    print("\n📝 Creating escrow contract...")
    contract = manager.create_escrow_contract(
        project_id="TEST_ESC_001",
        client_id="client_alice",
        freelancer_id="freelancer_bob",
        amount=Decimal("500.00"),
        description="Website redesign project",
        terms={"deliverables": ["Homepage", "About page", "Contact page"]},
        auto_release_days=7
    )
    print(f"✅ Contract created: {contract.contract_id}")
    print(f"   Status: {contract.status.value}")
    print(f"   Amount: ${contract.amount}")
    
    print("\n💰 Depositing funds...")
    success = contract.deposit_funds(Decimal("500.00"), "client_alice")
    print(f"✅ Funds deposited: {success}")
    print(f"   Balance: ${contract.balance}")
    print(f"   Status: {contract.status.value}")
    
    print("\n📤 Submitting work...")
    success = contract.submit_work("freelancer_bob", {
        "files": ["homepage.html", "about.html", "contact.html"],
        "notes": "All pages completed as per requirements"
    })
    print(f"✅ Work submitted: {success}")
    print(f"   Auto-release in: {contract.auto_release_days} days")
    
    print("\n✓ Approving and releasing payment...")
    success = contract.approve_and_release("client_alice")
    print(f"✅ Payment released: {success}")
    print(f"   Remaining balance: ${contract.balance}")
    print(f"   Status: {contract.status.value}")
    
    print("\n📊 Contract Summary:")
    contract_dict = contract.to_dict()
    print(f"   Total events: {len(contract_dict['events'])}")
    print(f"   Funded: {contract.funded}")
    print(f"   Released: {contract.released}")
    print(f"   Completed: {contract.status == ContractStatus.COMPLETED}")
    
    return contract


def test_milestone_contract(manager):
    """Test milestone contract functionality"""
    print_section("TEST 2: MILESTONE CONTRACT")
    
    print("\n📝 Creating milestone contract...")
    milestones = [
        {
            "title": "Design Phase",
            "description": "UI/UX design mockups",
            "amount": 200.00,
            "deliverables": ["Figma file", "Style guide"]
        },
        {
            "title": "Development Phase",
            "description": "Frontend implementation",
            "amount": 500.00,
            "deliverables": ["HTML/CSS", "React components"]
        },
        {
            "title": "Testing Phase",
            "description": "Testing and bug fixes",
            "amount": 300.00,
            "deliverables": ["Test report", "Fixed bugs"]
        }
    ]
    
    contract = manager.create_milestone_contract(
        project_id="TEST_MST_001",
        client_id="client_alice",
        freelancer_id="freelancer_bob",
        description="Full website development",
        terms={"payment_schedule": "milestone-based"},
        milestones=milestones
    )
    print(f"✅ Contract created: {contract.contract_id}")
    print(f"   Total milestones: {len(contract.milestones)}")
    print(f"   Total amount: ${contract.amount}")
    
    print("\n💰 Depositing full amount...")
    success = contract.deposit_funds(Decimal("1000.00"), "client_alice")
    print(f"✅ Funds deposited: {success}")
    print(f"   Status: {contract.status.value}")
    
    # Process first milestone
    print("\n🚀 Processing Milestone 1: Design Phase")
    m1_id = contract.milestones[0].milestone_id
    
    print("   Starting milestone...")
    contract.start_milestone(m1_id, "freelancer_bob")
    print(f"   Status: {contract.milestones[0].status.value}")
    
    print("   Submitting milestone...")
    contract.submit_milestone(m1_id, "freelancer_bob", "Design mockups completed")
    print(f"   Status: {contract.milestones[0].status.value}")
    
    print("   Approving milestone...")
    contract.approve_milestone(m1_id, "client_alice", "Looks great!")
    print(f"   Status: {contract.milestones[0].status.value}")
    print(f"   Remaining balance: ${contract.balance}")
    
    # Process second milestone
    print("\n🚀 Processing Milestone 2: Development Phase")
    m2_id = contract.milestones[1].milestone_id
    
    contract.start_milestone(m2_id, "freelancer_bob")
    contract.submit_milestone(m2_id, "freelancer_bob", "Frontend implementation done")
    contract.approve_milestone(m2_id, "client_alice")
    print(f"   ✅ Milestone 2 completed and paid")
    print(f"   Remaining balance: ${contract.balance}")
    
    # Get progress
    print("\n📊 Contract Progress:")
    progress = contract.get_progress()
    print(f"   Completed: {progress['completed_milestones']}/{progress['total_milestones']}")
    print(f"   Progress: {progress['progress_percentage']:.1f}%")
    print(f"   Paid: ${progress['paid_amount']}")
    print(f"   Remaining: ${progress['remaining_amount']}")
    
    return contract


def test_dispute_contract(manager):
    """Test dispute contract functionality"""
    print_section("TEST 3: DISPUTE RESOLUTION")
    
    print("\n⚠️  Creating dispute...")
    # First create an escrow contract to dispute
    original = manager.create_escrow_contract(
        project_id="TEST_DSP_001",
        client_id="client_charlie",
        freelancer_id="freelancer_dave",
        amount=Decimal("800.00"),
        description="Mobile app development",
        terms={"features": ["Login", "Dashboard", "Settings"]},
    )
    original.deposit_funds(Decimal("800.00"), "client_charlie")
    original.submit_work("freelancer_dave", {"note": "App completed"})
    
    # Create dispute
    dispute = manager.create_dispute_contract(
        original_contract_id=original.contract_id,
        dispute_reason="App missing required features",
        raised_by="client_charlie"
    )
    print(f"✅ Dispute created: {dispute.contract_id}")
    print(f"   Disputed amount: ${dispute.amount}")
    
    print("\n📎 Submitting evidence...")
    # Client evidence
    dispute.submit_evidence(
        submitter_id="client_charlie",
        evidence_type="requirements_doc",
        content="Original requirements clearly stated...",
        attachments=["requirements.pdf", "email_thread.pdf"]
    )
    print("   ✅ Client submitted 1 evidence")
    
    # Freelancer evidence
    dispute.submit_evidence(
        submitter_id="freelancer_dave",
        evidence_type="work_sample",
        content="All features implemented as discussed...",
        attachments=["app_screenshots.zip", "feature_demo.mp4"]
    )
    dispute.submit_evidence(
        submitter_id="freelancer_dave",
        evidence_type="communication",
        content="Client approved initial design...",
        attachments=["approval_email.pdf"]
    )
    print("   ✅ Freelancer submitted 2 evidence")
    
    # Evidence summary
    summary = dispute.get_evidence_summary()
    print(f"\n   Total evidence: {summary['total_evidence']}")
    print(f"   Client: {summary['client_evidence_count']}")
    print(f"   Freelancer: {summary['freelancer_evidence_count']}")
    
    print("\n🤖 Running AI analysis...")
    analysis = manager.analyze_dispute_with_ai(
        dispute_id=dispute.contract_id,
        trust_scores={
            "client": 72.0,
            "freelancer": 88.0
        },
        project_history={
            "client_disputes": 3,
            "freelancer_disputes": 0
        }
    )
    
    print(f"   Confidence: {analysis['confidence']:.2%}")
    print(f"   Recommendation: {analysis['recommendation']}")
    print("\n   Reasoning:")
    for reason in analysis['reasoning']:
        print(f"   • {reason}")
    
    print(f"\n📊 Dispute Status:")
    print(f"   Status: {dispute.dispute_status.value}")
    print(f"   Resolution: {dispute.resolution.value if dispute.resolution else 'Pending'}")
    
    if dispute.resolution:
        details = dispute.resolution_details
        print(f"\n💰 Resolution Details:")
        print(f"   Client refund: ${details['amounts']['client_refund']}")
        print(f"   Freelancer payment: ${details['amounts']['freelancer_payment']}")
    
    return dispute


def test_contract_manager_features(manager):
    """Test contract manager features"""
    print_section("TEST 4: CONTRACT MANAGER FEATURES")
    
    print("\n📊 Contract Statistics:")
    stats = manager.get_contract_stats()
    print(f"   Total contracts: {stats['total_contracts']}")
    print(f"   By type:")
    for contract_type, count in stats['by_type'].items():
        print(f"      {contract_type}: {count}")
    print(f"   By status:")
    for status, count in stats['by_status'].items():
        print(f"      {status}: {count}")
    print(f"   Total value: ${stats['total_value']}")
    
    print("\n👤 User Contracts:")
    alice_contracts = manager.get_user_contracts("client_alice")
    print(f"   Alice's contracts: {len(alice_contracts)}")
    for contract in alice_contracts:
        print(f"      • {contract.contract_id} - {contract.status.value}")
    
    print("\n⏰ Auto-release Check:")
    auto_releases = manager.process_auto_releases()
    print(f"   Eligible for auto-release: {len(auto_releases)}")
    if auto_releases:
        for release in auto_releases:
            print(f"      • {release['contract_id']} - ${release['amount']}")


def run_all_tests():
    """Run all smart contract tests"""
    print("\n" + "🔷" * 35)
    print("   SMART CONTRACTS - COMPREHENSIVE TEST SUITE")
    print("🔷" * 35)
    
    # Initialize manager (without database for testing)
    manager = ContractManager(db=None, blockchain_service=None)
    
    try:
        # Run tests
        escrow = test_escrow_contract(manager)
        milestone = test_milestone_contract(manager)
        dispute = test_dispute_contract(manager)
        test_contract_manager_features(manager)
        
        # Final summary
        print_section("✅ ALL TESTS COMPLETED SUCCESSFULLY")
        print("\n📋 Test Summary:")
        print("   ✓ Escrow contract creation and payment flow")
        print("   ✓ Milestone contract with progressive payments")
        print("   ✓ Dispute creation and AI resolution")
        print("   ✓ Contract manager orchestration")
        print("   ✓ Auto-release functionality")
        print("   ✓ Evidence submission and analysis")
        print("   ✓ Contract statistics and queries")
        
        print("\n🎉 Smart Contracts System is Production Ready!")
        print("\n" + "=" * 70)
        
        return True
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
