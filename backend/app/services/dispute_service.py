"""
Dispute Service
Business logic for dispute handling and AI-powered resolution
"""

from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from ..models.project import Project, ProjectStatus


class DisputeService:
    """Dispute handling service"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def raise_dispute(
        self,
        project_id: int,
        raised_by: int,
        reason: str,
        evidence: Optional[str] = None
    ) -> dict:
        """Raise a dispute for a project"""
        project = self.db.query(Project).filter(Project.id == project_id).first()
        
        if not project:
            raise ValueError("Project not found")
        
        # Update project
        project.dispute_raised = True
        project.dispute_resolved = False
        project.status = ProjectStatus.DISPUTED
        
        # Store dispute details in resolution field temporarily
        dispute_data = {
            "raised_by": raised_by,
            "raised_at": datetime.utcnow().isoformat(),
            "reason": reason,
            "evidence": evidence
        }
        
        import json
        project.dispute_resolution = json.dumps(dispute_data)
        
        self.db.commit()
        
        return {
            "id": project_id,
            "status": "dispute_raised",
            "raised_at": datetime.utcnow()
        }
    
    def ai_resolve_dispute(self, project_id: int) -> dict:
        """
        AI-powered dispute resolution
        Analyzes project data and suggests resolution
        """
        project = self.db.query(Project).filter(Project.id == project_id).first()
        
        if not project:
            raise ValueError("Project not found")
        
        # Analyze project data
        analysis = self._analyze_project_for_dispute(project)
        
        # Generate recommendation
        recommendation = self._generate_resolution_recommendation(analysis)
        
        return {
            "project_id": project_id,
            "recommendation": recommendation["decision"],
            "confidence": recommendation["confidence"],
            "reasoning": recommendation["reasoning"],
            "suggested_action": recommendation["action"]
        }
    
    def _analyze_project_for_dispute(self, project: Project) -> dict:
        """Analyze project data for dispute resolution"""
        analysis = {
            "delivered_on_time": project.delivered_on_time,
            "quality_rating": project.quality_rating,
            "communication_rating": project.communication_rating,
            "completion_time": project.completion_time_days,
            "deadline": project.deadline_days,
            "revision_requests": project.revision_requests,
            "messages_exchanged": project.messages_exchanged
        }
        
        return analysis
    
    def _generate_resolution_recommendation(self, analysis: dict) -> dict:
        """Generate AI-powered resolution recommendation"""
        # Simple rule-based logic (can be enhanced with ML)
        score = 0
        reasoning = []
        
        # Timeliness check
        if analysis["delivered_on_time"]:
            score += 30
            reasoning.append("Project delivered on time")
        else:
            score -= 20
            reasoning.append("Project delivered late")
        
        # Quality check
        if analysis["quality_rating"] and analysis["quality_rating"] >= 4.0:
            score += 30
            reasoning.append("High quality rating")
        elif analysis["quality_rating"] and analysis["quality_rating"] < 3.0:
            score -= 20
            reasoning.append("Low quality rating")
        
        # Communication check
        if analysis["communication_rating"] and analysis["communication_rating"] >= 4.0:
            score += 20
            reasoning.append("Good communication")
        elif analysis["communication_rating"] and analysis["communication_rating"] < 3.0:
            score -= 10
            reasoning.append("Poor communication")
        
        # Revision check
        if analysis["revision_requests"] > 3:
            score -= 15
            reasoning.append("Multiple revision requests")
        
        # Determine decision
        if score > 30:
            decision = "favor_freelancer"
            action = "Release full payment to freelancer"
            confidence = 0.85
        elif score < -20:
            decision = "favor_client"
            action = "Refund client, withhold payment from freelancer"
            confidence = 0.80
        else:
            decision = "partial_both"
            action = "Partial refund to client, partial payment to freelancer"
            confidence = 0.70
        
        return {
            "decision": decision,
            "confidence": confidence,
            "reasoning": "; ".join(reasoning),
            "action": action,
            "score": score
        }
    
    def finalize_dispute_resolution(
        self,
        project_id: int,
        resolution_decision: str,
        resolved_by: int
    ) -> dict:
        """Finalize dispute resolution"""
        project = self.db.query(Project).filter(Project.id == project_id).first()
        
        if not project:
            raise ValueError("Project not found")
        
        # Update project
        project.dispute_resolved = True
        project.status = ProjectStatus.COMPLETED if resolution_decision == "accept_freelancer" else ProjectStatus.CANCELLED
        
        # Store resolution
        resolution_data = {
            "resolved_by": resolved_by,
            "resolved_at": datetime.utcnow().isoformat(),
            "decision": resolution_decision,
            "final_status": project.status
        }
        
        import json
        current_data = json.loads(project.dispute_resolution) if project.dispute_resolution else {}
        current_data.update(resolution_data)
        project.dispute_resolution = json.dumps(current_data)
        
        self.db.commit()
        
        return {
            "project_id": project_id,
            "status": project.status,
            "resolution": resolution_decision
        }
    
    def get_project_disputes(self, project_id: int) -> List[dict]:
        """Get all disputes for a project"""
        project = self.db.query(Project).filter(Project.id == project_id).first()
        
        if not project or not project.dispute_raised:
            return []
        
        # Parse dispute data
        import json
        if project.dispute_resolution:
            dispute_data = json.loads(project.dispute_resolution)
            return [dispute_data]
        
        return []
    
    def get_user_disputes(
        self,
        user_id: int,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 50
    ) -> List[dict]:
        """Get all disputes involving a user"""
        query = self.db.query(Project).filter(
            (Project.freelancer_id == user_id) | (Project.client_id == user_id),
            Project.dispute_raised == True
        )
        
        if status == "pending":
            query = query.filter(Project.dispute_resolved == False)
        elif status == "resolved":
            query = query.filter(Project.dispute_resolved == True)
        
        projects = query.offset(skip).limit(limit).all()
        
        disputes = []
        for project in projects:
            import json
            dispute_data = json.loads(project.dispute_resolution) if project.dispute_resolution else {}
            
            disputes.append({
                "project_id": project.id,
                "project_title": project.title,
                "status": "resolved" if project.dispute_resolved else "pending",
                "raised_at": dispute_data.get("raised_at"),
                "resolved_at": dispute_data.get("resolved_at"),
                "decision": dispute_data.get("decision")
            })
        
        return disputes
    
    def get_all_disputes(
        self,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 50
    ) -> List[dict]:
        """
        H-2 Fix: Return all disputes in the system (admin/list view).
        Called when GET /api/disputes is hit without a user_id.
        """
        query = self.db.query(Project).filter(Project.dispute_raised == True)

        if status == "pending":
            query = query.filter(Project.dispute_resolved == False)
        elif status == "resolved":
            query = query.filter(Project.dispute_resolved == True)

        projects = query.order_by(Project.created_at.desc()).offset(skip).limit(limit).all()

        disputes = []
        import json
        for project in projects:
            dispute_data = json.loads(project.dispute_resolution) if project.dispute_resolution else {}
            disputes.append({
                "id": project.id,
                "project_id": project.id,
                "project_title": project.title,
                "status": "resolved" if project.dispute_resolved else "pending",
                "raised_by": dispute_data.get("raised_by"),
                "raised_at": dispute_data.get("raised_at"),
                "reason": dispute_data.get("reason", ""),
                "evidence": dispute_data.get("evidence"),
                "resolution": dispute_data.get("decision"),
                "votes": dispute_data.get("votes", {"favor_client": 0, "favor_freelancer": 0}),
            })
        return disputes

    def get_dispute_statistics(self, user_id: int) -> dict:
        """Get dispute statistics for a user"""
        all_disputes = self.get_user_disputes(user_id, limit=1000)
        
        total_disputes = len(all_disputes)
        resolved_disputes = len([d for d in all_disputes if d["status"] == "resolved"])
        pending_disputes = total_disputes - resolved_disputes
        
        # Calculate win rate (simplified)
        won_disputes = len([d for d in all_disputes if d.get("decision") in ["accept_freelancer", "accept_client"]])
        win_rate = (won_disputes / total_disputes * 100) if total_disputes > 0 else 0
        
        return {
            "user_id": user_id,
            "total_disputes": total_disputes,
            "resolved_disputes": resolved_disputes,
            "pending_disputes": pending_disputes,
            "resolution_rate": (resolved_disputes / total_disputes * 100) if total_disputes > 0 else 0,
            "win_rate": win_rate
        }
