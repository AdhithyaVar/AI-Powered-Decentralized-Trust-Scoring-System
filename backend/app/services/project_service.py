"""
Project Service
Business logic for project operations
"""

from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from ..models.project import Project, ProjectStatus
from ..schemas.project import ProjectCreate, ProjectUpdate


class ProjectService:
    """Project service"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create_project(self, project: ProjectCreate, client_id: int) -> Project:
        """Create new project"""
        db_project = Project(
            title=project.title,
            description=project.description,
            project_value=project.project_value if project.project_value is not None else 0.0,
            deadline_days=project.deadline_days,
            freelancer_id=project.freelancer_id,
            client_id=client_id,
            status=ProjectStatus.PENDING
        )
        
        self.db.add(db_project)
        self.db.commit()
        self.db.refresh(db_project)
        
        return db_project
    
    def get_project(self, project_id: int) -> Optional[Project]:
        """Get project by ID"""
        return self.db.query(Project).filter(Project.id == project_id).first()
    
    def get_projects(
        self,
        skip: int = 0,
        limit: int = 100,
        status: Optional[str] = None,
        freelancer_id: Optional[int] = None,
        client_id: Optional[int] = None
    ) -> List[Project]:
        """Get list of projects with filters"""
        query = self.db.query(Project)
        
        if status:
            query = query.filter(Project.status == status)
        if freelancer_id:
            query = query.filter(Project.freelancer_id == freelancer_id)
        if client_id:
            query = query.filter(Project.client_id == client_id)
        
        return query.offset(skip).limit(limit).all()
    
    def update_project(self, project_id: int, project_update: ProjectUpdate) -> Optional[Project]:
        """Update project"""
        project = self.get_project(project_id)
        
        if not project:
            return None
        
        update_data = project_update.dict(exclude_unset=True)
        for key, value in update_data.items():
            setattr(project, key, value)
        
        self.db.commit()
        self.db.refresh(project)
        
        return project
    
    def start_project(self, project_id: int) -> Optional[Project]:
        """Start a project"""
        project = self.get_project(project_id)
        
        if not project:
            return None
        
        project.status = ProjectStatus.IN_PROGRESS
        project.started_at = datetime.utcnow()
        
        self.db.commit()
        self.db.refresh(project)
        
        return project
    
    def complete_project(self, project_id: int) -> Optional[Project]:
        """Complete a project"""
        project = self.get_project(project_id)
        
        if not project:
            return None
        
        project.status = ProjectStatus.COMPLETED
        project.completed_at = datetime.utcnow()
        
        # Calculate completion time
        if project.started_at:
            completion_time = (project.completed_at - project.started_at).days
            project.completion_time_days = completion_time
            project.delivered_on_time = completion_time <= project.deadline_days
        
        self.db.commit()
        self.db.refresh(project)
        
        return project
    
    def rate_project(self, project_id: int, quality_rating: float, communication_rating: float):
        """Rate a project"""
        project = self.get_project(project_id)
        
        if not project:
            return None
        
        project.quality_rating = quality_rating
        project.communication_rating = communication_rating
        
        self.db.commit()
        
        return True
    
    def get_user_projects(self, user_id: int, skip: int = 0, limit: int = 100) -> List[Project]:
        """Get all projects for a user"""
        return self.db.query(Project).filter(
            (Project.freelancer_id == user_id) | (Project.client_id == user_id)
        ).offset(skip).limit(limit).all()
