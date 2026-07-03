"""
Project Pydantic Schemas
Data validation for project-related operations
"""

from pydantic import BaseModel, Field, validator
from typing import Optional
from datetime import datetime


class ProjectBase(BaseModel):
    """Base project schema"""
    title: str = Field(..., min_length=5, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    project_value: Optional[float] = Field(default=0.0, ge=0.0)
    deadline_days: int = Field(..., ge=1, le=365)


class ProjectCreate(ProjectBase):
    """Schema for creating a project"""
    freelancer_id: int = Field(..., gt=0)
    
    @validator('project_value', pre=True, always=True)
    def validate_project_value(cls, v):
        """Validate project value is reasonable, default to 0 if not provided"""
        if v is None:
            return 0.0
        if v > 1000000:
            raise ValueError('Project value cannot exceed $1,000,000')
        return v


class ProjectUpdate(BaseModel):
    """Schema for updating a project"""
    status: Optional[str] = Field(None, pattern="^(pending|in_progress|completed|disputed|cancelled)$")
    quality_rating: Optional[float] = Field(None, ge=1.0, le=5.0)
    communication_rating: Optional[float] = Field(None, ge=1.0, le=5.0)
    completion_time_days: Optional[float] = Field(None, ge=0.0)
    delivered_on_time: Optional[bool] = None
    revision_requests: Optional[int] = Field(None, ge=0)
    
    class Config:
        from_attributes = True


class ProjectResponse(BaseModel):
    """Schema for project response"""
    id: int
    freelancer_id: int
    client_id: int
    title: str
    description: Optional[str]
    project_value: float
    status: str
    deadline_days: int
    completion_time_days: Optional[float]
    delivered_on_time: bool
    quality_rating: Optional[float]
    communication_rating: Optional[float]
    dispute_raised: bool
    dispute_resolved: bool
    revision_requests: int
    messages_exchanged: int
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class ProjectStats(BaseModel):
    """Schema for project statistics"""
    total_projects: int
    completed_projects: int
    in_progress_projects: int
    disputed_projects: int
    avg_completion_time: float
    on_time_delivery_rate: float
    avg_quality_rating: float
    avg_communication_rating: float
