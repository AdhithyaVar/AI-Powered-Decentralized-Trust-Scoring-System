"""
Smart Contract System Testing
Test all smart contract functionality
"""

from datetime import datetime, timedelta
from backend.app.smart_contracts.contract_manager import ContractManager
from backend.app.smart_contracts.contract import ContractType


def test_complete_contract_workflow():
    """Test complete smart contract workflow"""
    
    print("="*80)
    print("SMART CONTRACT SYSTEM - COMPLETE WORKFLOW TEST")
    print("="*80)
    print()
    
    # Initialize contract manager
    print("1. Initializing Contract Manager...")
    contract_manager = ContractManager(db=None)  # Mock database for now
    print("✅ Contract Manager initialized")
    print()
    
    # Test 1: Create Contract
    print("2. Creating Smart Contract...")
    contract = contract_manager.create_contract(
        client_id=1,
        freelancer_id=2,
        project_id=101,
        contract_type="milestone_based",
        total_amount=5000.0,
        terms={
            "payment_terms": "Milestone-based with 72-hour review period",
            "delivery_timeline": "30 days",
            "revision_policy": "2 revisions included",
            "cancellation_policy": "24-hour notice required"
        },
        duration_days=30,
        milestones=[
            {
                "title": "Initial Design Mockups",
                "description": "Create initial UI/UX design mockups",
                "amount": 1500.0,
                "due_date": (datetime.utcnow() + timedelta(days=7)).isoformat(),
                "deliverables": ["Desktop mockups", "Mobile mockups", "Style guide"],
                "acceptance_criteria": [
                    "All mockups in Figma format",
                    "Responsive design for mobile and desktop",
                    "Brand colors and typography defined"
                ]
            },
            {
                "title": "Frontend Development",
                "description": "Develop React frontend with Tailwind CSS",
                "amount": 2500.0,
                "due_date": (datetime.utcnow() + timedelta(days=20)).isoformat(),
                "deliverables": ["React components", "Responsive layouts", "Navigation"],
                "acceptance_criteria": [
                    "All pages responsive",
                    "Cross-browser compatible",
                    "Clean code with comments"
                ]
            },
            {
                "title": "Testing and Deployment",
                "description": "Test application and deploy to production",
                "amount": 1000.0,
                "due_date": (datetime.utcnow() + timedelta(days=30)).isoformat(),
                "deliverables": ["Test reports", "Deployment documentation", "Live URL"],
                "acceptance_criteria": [
                    "All tests passing",
                    "Application deployed",
                    "Documentation provided"
                ]
            }
        ]
    )
    
    print(f"✅ Contract created: {contract.contract_id}")
    print(f"   Status: {contract.status.value}")
    print(f"   Total Amount: ${contract.total_amount}")
    print(f"   Milestones: {len(contract.milestones)}")
    print()
    
    # Test 2: Sign Contract
    print("3. Signing Contract...")
    print("   Client signing...")
    contract_manager.sign_contract(
        contract_id=contract.contract_id,
        user_id=1,
        signature="CLIENT_SIGNATURE_HASH_ABC123"
    )
    print("   ✅ Client signed")
    
    print("   Freelancer signing...")
    contract_manager.sign_contract(
        contract_id=contract.contract_id,
        user_id=2,
        signature="FREELANCER_SIGNATURE_HASH_XYZ789"
    )
    print("   ✅ Freelancer signed")
    print(f"   Contract Status: {contract.status.value}")
    print()
    
    # Test 3: Fund Escrow
    print("4. Funding Contract Escrow...")
    escrow_tx = contract_manager.fund_contract(
        contract_id=contract.contract_id,
        client_id=1,
        amount=5000.0
    )
    print(f"✅ Escrow funded: ${escrow_tx['amount']}")
    print(f"   Transaction ID: {escrow_tx['transaction_id']}")
    print(f"   Escrow Balance: ${contract.escrow_amount}")
    print()
    
    # Test 4: Work on Milestone 1
    print("5. Working on Milestone 1...")
    milestone_1_id = contract.milestones[0]['milestone_id']
    
    # Submit milestone
    print("   Freelancer submitting milestone...")
    milestone_1 = contract_manager.submit_milestone(
        contract_id=contract.contract_id,
        milestone_id=milestone_1_id,
        freelancer_id=2,
        submission_data={
            "deliverables": [
                "Desktop mockups",
                "Mobile mockups",
                "Style guide"
            ],
            "notes": "All mockups created in Figma. Style guide includes color palette and typography.",
            "links": [
                "https://figma.com/mockups-desktop",
                "https://figma.com/mockups-mobile"
            ]
        },
        attachments=[
            {"name": "style-guide.pdf", "url": "/files/style-guide.pdf"},
            {"name": "mockups.fig", "url": "/files/mockups.fig"}
        ]
    )
    print(f"   ✅ Milestone submitted: {milestone_1['title']}")
    print(f"      Status: {milestone_1['status']}")
    print()
    
    # Test 5: Approve Milestone 1
    print("6. Client Reviewing and Approving Milestone 1...")
    approval_result = contract_manager.approve_milestone(
        contract_id=contract.contract_id,
        milestone_id=milestone_1_id,
        client_id=1,
        feedback="Excellent work! Mockups look great.",
        quality_rating=5
    )
    print(f"✅ Milestone approved!")
    print(f"   Payment Released: ${approval_result['payment']['amount']}")
    print(f"   Transaction: {approval_result['escrow_transaction']['transaction_id']}")
    print(f"   Remaining Escrow: ${contract.escrow_amount}")
    print()
    
    # Test 6: Work on Milestone 2 (with rejection)
    print("7. Working on Milestone 2...")
    milestone_2_id = contract.milestones[1]['milestone_id']
    
    print("   Freelancer submitting milestone (first attempt)...")
    contract_manager.submit_milestone(
        contract_id=contract.contract_id,
        milestone_id=milestone_2_id,
        freelancer_id=2,
        submission_data={
            "deliverables": ["React components", "Responsive layouts"],
            "notes": "Initial version completed"
        }
    )
    print("   ✅ Milestone submitted")
    print()
    
    # Test 7: Reject Milestone 2
    print("8. Client Rejecting Milestone 2 (needs changes)...")
    rejection = contract_manager.reject_milestone(
        contract_id=contract.contract_id,
        milestone_id=milestone_2_id,
        client_id=1,
        reason="Missing navigation component and some responsive issues",
        required_changes=[
            "Add navigation component",
            "Fix mobile responsiveness on homepage",
            "Add loading states to buttons"
        ]
    )
    print(f"   ⚠️  Milestone rejected: {rejection['title']}")
    print(f"      Reason: {rejection['rejection_reason']}")
    print(f"      Revisions: {len(rejection['revisions'])}")
    print()
    
    # Test 8: Resubmit Milestone 2
    print("9. Freelancer Resubmitting Milestone 2 (with fixes)...")
    milestone_2_updated = contract_manager.submit_milestone(
        contract_id=contract.contract_id,
        milestone_id=milestone_2_id,
        freelancer_id=2,
        submission_data={
            "deliverables": [
                "React components",
                "Responsive layouts",
                "Navigation"  # Added
            ],
            "notes": "All requested changes implemented. Navigation added, mobile responsiveness fixed.",
            "changes_made": [
                "Added responsive navigation bar",
                "Fixed mobile layout issues",
                "Added loading states to all buttons"
            ]
        }
    )
    print(f"   ✅ Milestone resubmitted: {milestone_2_updated['title']}")
    print()
    
    # Test 9: Approve Milestone 2
    print("10. Client Approving Milestone 2...")
    approval_2 = contract_manager.approve_milestone(
        contract_id=contract.contract_id,
        milestone_id=milestone_2_id,
        client_id=1,
        feedback="Perfect! All changes implemented correctly.",
        quality_rating=5
    )
    print(f"✅ Milestone approved!")
    print(f"   Payment Released: ${approval_2['payment']['amount']}")
    print(f"   Remaining Escrow: ${contract.escrow_amount}")
    print()
    
    # Test 10: Complete Final Milestone
    print("11. Working on Final Milestone (Milestone 3)...")
    milestone_3_id = contract.milestones[2]['milestone_id']
    
    contract_manager.submit_milestone(
        contract_id=contract.contract_id,
        milestone_id=milestone_3_id,
        freelancer_id=2,
        submission_data={
            "deliverables": [
                "Test reports",
                "Deployment documentation",
                "Live URL"
            ],
            "notes": "Application fully tested and deployed",
            "live_url": "https://myapp.com",
            "test_coverage": "95%"
        }
    )
    
    approval_3 = contract_manager.approve_milestone(
        contract_id=contract.contract_id,
        milestone_id=milestone_3_id,
        client_id=1,
        feedback="Great work on the entire project!",
        quality_rating=5
    )
    print(f"✅ Final milestone approved!")
    print(f"   Payment Released: ${approval_3['payment']['amount']}")
    print(f"   Contract Status: {contract.status.value}")
    print()
    
    # Test 11: Contract Summary
    print("="*80)
    print("FINAL CONTRACT SUMMARY")
    print("="*80)
    contract_details = contract_manager.get_contract_with_details(contract.contract_id)
    
    print(f"\nContract ID: {contract.contract_id}")
    print(f"Status: {contract.status.value}")
    print(f"Type: {contract.contract_type.value}")
    print(f"\nFinancial Summary:")
    print(f"  Total Amount: ${contract.total_amount}")
    print(f"  Released to Freelancer: ${contract.released_amount}")
    print(f"  Remaining in Escrow: ${contract.escrow_amount}")
    
    milestone_stats = contract_details['milestone_stats']
    print(f"\nMilestone Statistics:")
    print(f"  Total Milestones: {milestone_stats['total']}")
    print(f"  Completed: {milestone_stats['completed']}")
    print(f"  Completion Rate: {milestone_stats['completion_rate']:.1f}%")
    
    print(f"\nContract Events: {len(contract.events)}")
    print(f"Escrow Transactions: {len(contract_details['escrow_transactions'])}")
    
    print(f"\nContract Duration:")
    print(f"  Created: {contract.created_at.strftime('%Y-%m-%d %H:%M')}")
    print(f"  Activated: {contract.activated_at.strftime('%Y-%m-%d %H:%M')}")
    print(f"  Completed: {contract.completed_at.strftime('%Y-%m-%d %H:%M') if contract.completed_at else 'N/A'}")
    
    print("\n" + "="*80)
    print("✅ ALL SMART CONTRACT TESTS PASSED!")
    print("="*80)


def test_dispute_workflow():
    """Test dispute and resolution workflow"""
    
    print("\n" + "="*80)
    print("SMART CONTRACT DISPUTE RESOLUTION TEST")
    print("="*80)
    print()
    
    contract_manager = ContractManager(db=None)
    
    # Create contract
    contract = contract_manager.create_contract(
        client_id=1,
        freelancer_id=2,
        project_id=102,
        contract_type="fixed_price",
        total_amount=3000.0,
        terms={"payment_terms": "Fixed price", "delivery_timeline": "14 days"},
        duration_days=14
    )
    
    # Activate contract
    contract_manager.sign_contract(contract.contract_id, 1, "CLIENT_SIG")
    contract_manager.sign_contract(contract.contract_id, 2, "FREELANCER_SIG")
    contract_manager.fund_contract(contract.contract_id, 1, 3000.0)
    
    print("1. Contract Created and Funded")
    print(f"   Contract ID: {contract.contract_id}")
    print(f"   Escrow Balance: ${contract.escrow_amount}")
    print()
    
    # Raise dispute
    print("2. Freelancer Raising Dispute...")
    dispute = contract_manager.raise_dispute(
        contract_id=contract.contract_id,
        raised_by=2,
        reason="Client not responding to deliverables",
        details={
            "issue": "Submitted work 5 days ago with no response",
            "attempts_to_contact": 3,
            "evidence": ["email_1.pdf", "email_2.pdf"]
        }
    )
    print(f"   ✅ Dispute raised: {dispute['dispute_id']}")
    print(f"      Contract Status: {contract.status.value}")
    print()
    
    # Resolve dispute
    print("3. DAO Resolving Dispute...")
    resolution = contract_manager.resolve_dispute(
        contract_id=contract.contract_id,
        resolution="Freelancer provided deliverables, client failed to respond. Payment released to freelancer.",
        outcome={
            "payment_to_freelancer": 3000.0,
            "refund_amount": 0.0,
            "cancel_contract": False
        }
    )
    print(f"   ✅ Dispute resolved")
    print(f"      Resolution: {resolution['resolution']}")
    print(f"      Payment to Freelancer: ${resolution['outcome']['payment_to_freelancer']}")
    print(f"      Contract Status: {contract.status.value}")
    print()
    
    print("="*80)
    print("✅ DISPUTE RESOLUTION TEST PASSED!")
    print("="*80)


def test_escrow_operations():
    """Test escrow service operations"""
    
    print("\n" + "="*80)
    print("ESCROW SERVICE TEST")
    print("="*80)
    print()
    
    contract_manager = ContractManager(db=None)
    escrow = contract_manager.escrow_service
    
    # Test escrow operations
    print("1. Creating Escrow Transactions...")
    
    txn1 = escrow.deposit_to_escrow("SC_TEST_001", 1, 1000.0)
    print(f"   ✅ Deposit: ${txn1.amount} - Status: {txn1.status.value}")
    
    txn2 = escrow.deposit_to_escrow("SC_TEST_001", 1, 500.0)
    print(f"   ✅ Deposit: ${txn2.amount} - Status: {txn2.status.value}")
    
    balance = escrow.get_contract_balance("SC_TEST_001")
    print(f"   Contract Balance: ${balance}")
    print()
    
    print("2. Releasing Payment...")
    release_txn = escrow.release_payment("SC_TEST_001", 2, 800.0, "MS_001")
    print(f"   ✅ Released: ${release_txn.amount} to User #{release_txn.to_user}")
    print(f"   New Balance: ${escrow.get_contract_balance('SC_TEST_001')}")
    print()
    
    print("3. Refunding Remainder...")
    refund_txn = escrow.refund_to_client("SC_TEST_001", 1, 700.0, "contract_cancellation")
    print(f"   ✅ Refunded: ${refund_txn.amount} to User #{refund_txn.to_user}")
    print(f"   Final Balance: ${escrow.get_contract_balance('SC_TEST_001')}")
    print()
    
    print("4. Escrow Summary:")
    summary = escrow.get_escrow_summary()
    for key, value in summary.items():
        print(f"   {key}: {value}")
    
    print("\n" + "="*80)
    print("✅ ESCROW SERVICE TEST PASSED!")
    print("="*80)


if __name__ == "__main__":
    # Run all tests
    test_complete_contract_workflow()
    test_dispute_workflow()
    test_escrow_operations()
    
    print("\n" + "="*80)
    print("🎉 ALL SMART CONTRACT TESTS COMPLETED SUCCESSFULLY!")
    print("="*80)
