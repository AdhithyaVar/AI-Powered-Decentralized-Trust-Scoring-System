"""
Milestone Manager
Manages project milestones with automated tracking and validation
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional
from enum import Enum
import uuid


class MilestoneStatus(Enum):
    """Milestone status enumeration"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    COMPLETED = "completed"
    OVERDUE = "overdue"


class MilestoneManager:
    """
    Milestone management system
    Handles milestone tracking, validation, and automated workflows
    """
    
    def __init__(self):
        self.milestones: Dict[str, Dict] = {}
        self.auto_approval_enabled = False
        self.auto_approval_threshold_hours = 72  # Auto-approve if no response in 72 hours
    
    def create_milestone(
        self,
        contract_id: str,
        title: str,
        description: str,
        amount: float,
        due_date: datetime,
        deliverables: List[str],
        acceptance_criteria: List[str]
    ) -> Dict:
        """
        Create new milestone
        
        Args:
            contract_id: Associated contract ID
            title: Milestone title
            description: Detailed description
            amount: Payment amount
            due_date: Deadline
            deliverables: List of deliverable items
            acceptance_criteria: Criteria for acceptance
            
        Returns:
            Milestone details
        """
        milestone_id = f"MS_{uuid.uuid4().hex[:12].upper()}"
        
        milestone = {
            'milestone_id': milestone_id,
            'contract_id': contract_id,
            'title': title,
            'description': description,
            'amount': amount,
            'due_date': due_date.isoformat(),
            'deliverables': deliverables,
            'acceptance_criteria': acceptance_criteria,
            'status': MilestoneStatus.PENDING.value,
            'created_at': datetime.utcnow().isoformat(),
            'started_at': None,
            'submitted_at': None,
            'reviewed_at': None,
            'approved_at': None,
            'rejected_at': None,
            'completed_at': None,
            'submission_data': None,
            'review_feedback': None,
            'rejection_reason': None,
            'progress_percentage': 0,
            'attachments': [],
            'revisions': []
        }
        
        self.milestones[milestone_id] = milestone
        return milestone
    
    def start_milestone(self, milestone_id: str) -> bool:
        """
        Mark milestone as in progress
        
        Args:
            milestone_id: Milestone identifier
            
        Returns:
            True if successful
        """
        milestone = self._get_milestone(milestone_id)
        
        if milestone['status'] != MilestoneStatus.PENDING.value:
            raise ValueError("Can only start pending milestones")
        
        milestone['status'] = MilestoneStatus.IN_PROGRESS.value
        milestone['started_at'] = datetime.utcnow().isoformat()
        
        return True
    
    def update_progress(self, milestone_id: str, progress_percentage: int) -> bool:
        """
        Update milestone progress
        
        Args:
            milestone_id: Milestone identifier
            progress_percentage: Progress (0-100)
            
        Returns:
            True if successful
        """
        milestone = self._get_milestone(milestone_id)
        
        if not 0 <= progress_percentage <= 100:
            raise ValueError("Progress must be between 0 and 100")
        
        milestone['progress_percentage'] = progress_percentage
        milestone['last_updated'] = datetime.utcnow().isoformat()
        
        return True
    
    def submit_milestone(
        self,
        milestone_id: str,
        submission_data: Dict,
        attachments: Optional[List[Dict]] = None
    ) -> Dict:
        """
        Submit milestone for review
        
        Args:
            milestone_id: Milestone identifier
            submission_data: Submission details and deliverables
            attachments: Optional file attachments
            
        Returns:
            Updated milestone
        """
        milestone = self._get_milestone(milestone_id)
        
        if milestone['status'] not in [
            MilestoneStatus.PENDING.value,
            MilestoneStatus.IN_PROGRESS.value,
            MilestoneStatus.REJECTED.value
        ]:
            raise ValueError("Milestone cannot be submitted in current status")
        
        # Validate deliverables
        self._validate_deliverables(milestone, submission_data)
        
        milestone['status'] = MilestoneStatus.SUBMITTED.value
        milestone['submitted_at'] = datetime.utcnow().isoformat()
        milestone['submission_data'] = submission_data
        milestone['progress_percentage'] = 100
        
        if attachments:
            milestone['attachments'].extend(attachments)
        
        # Start auto-approval timer if enabled
        if self.auto_approval_enabled:
            milestone['auto_approval_deadline'] = (
                datetime.utcnow() + timedelta(hours=self.auto_approval_threshold_hours)
            ).isoformat()
        
        return milestone
    
    def review_milestone(
        self,
        milestone_id: str,
        reviewer_id: int,
        feedback: str
    ) -> Dict:
        """
        Put milestone under review
        
        Args:
            milestone_id: Milestone identifier
            reviewer_id: Reviewer user ID
            feedback: Initial review feedback
            
        Returns:
            Updated milestone
        """
        milestone = self._get_milestone(milestone_id)
        
        if milestone['status'] != MilestoneStatus.SUBMITTED.value:
            raise ValueError("Can only review submitted milestones")
        
        milestone['status'] = MilestoneStatus.UNDER_REVIEW.value
        milestone['reviewed_at'] = datetime.utcnow().isoformat()
        milestone['reviewer_id'] = reviewer_id
        milestone['review_feedback'] = feedback
        
        return milestone
    
    def approve_milestone(
        self,
        milestone_id: str,
        approved_by: int,
        feedback: Optional[str] = None,
        quality_rating: Optional[int] = None
    ) -> Dict:
        """
        Approve milestone
        
        Args:
            milestone_id: Milestone identifier
            approved_by: Approver user ID
            feedback: Approval feedback
            quality_rating: Quality rating (1-5)
            
        Returns:
            Updated milestone with payment trigger
        """
        milestone = self._get_milestone(milestone_id)
        
        if milestone['status'] not in [
            MilestoneStatus.SUBMITTED.value,
            MilestoneStatus.UNDER_REVIEW.value
        ]:
            raise ValueError("Milestone must be submitted or under review for approval")
        
        milestone['status'] = MilestoneStatus.APPROVED.value
        milestone['approved_at'] = datetime.utcnow().isoformat()
        milestone['approved_by'] = approved_by
        milestone['approval_feedback'] = feedback
        milestone['quality_rating'] = quality_rating
        
        # Trigger payment release (handled by smart contract)
        milestone['payment_triggered'] = True
        milestone['payment_trigger_time'] = datetime.utcnow().isoformat()
        
        return milestone
    
    def reject_milestone(
        self,
        milestone_id: str,
        rejected_by: int,
        reason: str,
        required_changes: List[str]
    ) -> Dict:
        """
        Reject milestone submission
        
        Args:
            milestone_id: Milestone identifier
            rejected_by: Rejector user ID
            reason: Rejection reason
            required_changes: List of required changes
            
        Returns:
            Updated milestone
        """
        milestone = self._get_milestone(milestone_id)
        
        if milestone['status'] not in [
            MilestoneStatus.SUBMITTED.value,
            MilestoneStatus.UNDER_REVIEW.value
        ]:
            raise ValueError("Milestone must be submitted or under review for rejection")
        
        # Store revision information
        revision = {
            'revision_number': len(milestone['revisions']) + 1,
            'rejected_at': datetime.utcnow().isoformat(),
            'rejected_by': rejected_by,
            'reason': reason,
            'required_changes': required_changes,
            'previous_submission': milestone['submission_data']
        }
        milestone['revisions'].append(revision)
        
        milestone['status'] = MilestoneStatus.REJECTED.value
        milestone['rejected_at'] = datetime.utcnow().isoformat()
        milestone['rejected_by'] = rejected_by
        milestone['rejection_reason'] = reason
        milestone['required_changes'] = required_changes
        milestone['progress_percentage'] = 75  # Reset to show work needed
        
        return milestone
    
    def complete_milestone(self, milestone_id: str) -> Dict:
        """
        Mark milestone as completed (after payment)
        
        Args:
            milestone_id: Milestone identifier
            
        Returns:
            Updated milestone
        """
        milestone = self._get_milestone(milestone_id)
        
        if milestone['status'] != MilestoneStatus.APPROVED.value:
            raise ValueError("Only approved milestones can be completed")
        
        milestone['status'] = MilestoneStatus.COMPLETED.value
        milestone['completed_at'] = datetime.utcnow().isoformat()
        
        return milestone
    
    def check_overdue_milestones(self) -> List[Dict]:
        """
        Check and mark overdue milestones
        
        Returns:
            List of overdue milestones
        """
        overdue = []
        now = datetime.utcnow()
        
        for milestone in self.milestones.values():
            due_date = datetime.fromisoformat(milestone['due_date'])
            
            if (milestone['status'] in [
                MilestoneStatus.PENDING.value,
                MilestoneStatus.IN_PROGRESS.value,
                MilestoneStatus.SUBMITTED.value
            ] and now > due_date):
                milestone['status'] = MilestoneStatus.OVERDUE.value
                milestone['overdue_days'] = (now - due_date).days
                overdue.append(milestone)
        
        return overdue
    
    def check_auto_approvals(self) -> List[Dict]:
        """
        Check milestones eligible for auto-approval
        
        Returns:
            List of auto-approved milestones
        """
        if not self.auto_approval_enabled:
            return []
        
        auto_approved = []
        now = datetime.utcnow()
        
        for milestone in self.milestones.values():
            if (milestone['status'] == MilestoneStatus.SUBMITTED.value
                and 'auto_approval_deadline' in milestone):
                
                deadline = datetime.fromisoformat(milestone['auto_approval_deadline'])
                
                if now > deadline:
                    # Auto-approve
                    milestone['status'] = MilestoneStatus.APPROVED.value
                    milestone['approved_at'] = datetime.utcnow().isoformat()
                    milestone['approved_by'] = 'system_auto_approval'
                    milestone['approval_feedback'] = (
                        f"Auto-approved after {self.auto_approval_threshold_hours} hours "
                        "with no client response"
                    )
                    milestone['payment_triggered'] = True
                    milestone['payment_trigger_time'] = datetime.utcnow().isoformat()
                    auto_approved.append(milestone)
        
        return auto_approved
    
    def get_milestone(self, milestone_id: str) -> Dict:
        """Get milestone by ID"""
        return self._get_milestone(milestone_id)
    
    def get_contract_milestones(self, contract_id: str) -> List[Dict]:
        """Get all milestones for a contract"""
        return [
            m for m in self.milestones.values()
            if m['contract_id'] == contract_id
        ]
    
    def get_milestone_statistics(self, contract_id: str) -> Dict:
        """
        Get statistics for contract milestones
        
        Args:
            contract_id: Contract identifier
            
        Returns:
            Statistics dictionary
        """
        milestones = self.get_contract_milestones(contract_id)
        
        if not milestones:
            return {
                'total': 0,
                'completed': 0,
                'in_progress': 0,
                'pending': 0,
                'overdue': 0,
                'completion_rate': 0.0,
                'total_amount': 0.0,
                'released_amount': 0.0
            }
        
        total = len(milestones)
        completed = sum(1 for m in milestones if m['status'] == MilestoneStatus.COMPLETED.value)
        in_progress = sum(1 for m in milestones if m['status'] == MilestoneStatus.IN_PROGRESS.value)
        pending = sum(1 for m in milestones if m['status'] == MilestoneStatus.PENDING.value)
        overdue = sum(1 for m in milestones if m['status'] == MilestoneStatus.OVERDUE.value)
        
        total_amount = sum(m['amount'] for m in milestones)
        released_amount = sum(
            m['amount'] for m in milestones
            if m['status'] in [MilestoneStatus.APPROVED.value, MilestoneStatus.COMPLETED.value]
        )
        
        return {
            'total': total,
            'completed': completed,
            'in_progress': in_progress,
            'pending': pending,
            'overdue': overdue,
            'completion_rate': (completed / total * 100) if total > 0 else 0.0,
            'total_amount': total_amount,
            'released_amount': released_amount,
            'pending_amount': total_amount - released_amount,
            'average_milestone_value': total_amount / total if total > 0 else 0.0
        }
    
    def _get_milestone(self, milestone_id: str) -> Dict:
        """Get milestone or raise error"""
        if milestone_id not in self.milestones:
            raise ValueError(f"Milestone {milestone_id} not found")
        return self.milestones[milestone_id]
    
    def _validate_deliverables(self, milestone: Dict, submission_data: Dict):
        """Validate submitted deliverables against requirements"""
        required_deliverables = set(milestone['deliverables'])
        submitted_deliverables = set(submission_data.get('deliverables', []))
        
        missing = required_deliverables - submitted_deliverables
        if missing:
            raise ValueError(f"Missing required deliverables: {', '.join(missing)}")
    
    def enable_auto_approval(self, threshold_hours: int = 72):
        """Enable auto-approval feature"""
        self.auto_approval_enabled = True
        self.auto_approval_threshold_hours = threshold_hours
    
    def disable_auto_approval(self):
        """Disable auto-approval feature"""
        self.auto_approval_enabled = False
