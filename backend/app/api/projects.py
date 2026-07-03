"""
Projects API Routes
Handles project CRUD operations
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from ..database import get_db
from ..schemas.project import ProjectCreate, ProjectResponse, ProjectUpdate
from ..services.project_service import ProjectService
from ..services.auth_service import AuthService
from .auth import oauth2_scheme

router = APIRouter()


async def get_current_user_dependency(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    """Dependency to get current authenticated user"""
    auth_service = AuthService(db)
    user = auth_service.get_current_user(token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials"
        )
    return user


@router.post("/", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    project: ProjectCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """
    Create a new project
    
    Only clients can create projects
    """
    if current_user.user_type != "client":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only clients can create projects"
        )
    
    project_service = ProjectService(db)
    new_project = project_service.create_project(project, current_user.id)
    
    return new_project


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: int,
    db: Session = Depends(get_db)
):
    """
    Get project by ID
    
    - **project_id**: Project ID to retrieve
    """
    project_service = ProjectService(db)
    project = project_service.get_project(project_id)
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    return project


@router.get("/", response_model=List[ProjectResponse])
async def get_projects(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    status: Optional[str] = Query(None, regex="^(pending|in_progress|completed|disputed|cancelled)$"),
    freelancer_id: Optional[int] = None,
    client_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """
    Get list of projects with filters
    
    - **skip**: Pagination offset
    - **limit**: Maximum results
    - **status**: Filter by project status
    - **freelancer_id**: Filter by freelancer
    - **client_id**: Filter by client
    """
    project_service = ProjectService(db)
    projects = project_service.get_projects(
        skip=skip,
        limit=limit,
        status=status,
        freelancer_id=freelancer_id,
        client_id=client_id
    )
    return projects


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: int,
    project_update: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """
    Update project details
    
    Only project participants can update
    """
    project_service = ProjectService(db)
    
    # Check if user is part of the project
    project = project_service.get_project(project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    if project.freelancer_id != current_user.id and project.client_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this project"
        )
    
    updated_project = project_service.update_project(project_id, project_update)
    return updated_project


@router.post("/{project_id}/start", response_model=ProjectResponse)
async def start_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """
    Start a project (change status to in_progress)
    
    Only freelancer can start
    """
    project_service = ProjectService(db)
    project = project_service.get_project(project_id)
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    if project.freelancer_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only freelancer can start the project"
        )
    
    if project.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot start project with status: {project.status}"
        )
    
    updated_project = project_service.start_project(project_id)
    return updated_project


@router.post("/{project_id}/complete", response_model=ProjectResponse)
async def complete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """
    Mark project as completed
    
    Only freelancer can mark as complete
    """
    project_service = ProjectService(db)
    project = project_service.get_project(project_id)
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    if project.freelancer_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only freelancer can complete the project"
        )
    
    if project.status != "in_progress":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot complete project with status: {project.status}"
        )
    
    updated_project = project_service.complete_project(project_id)
    return updated_project


@router.post("/{project_id}/rate")
async def rate_project(
    project_id: int,
    quality_rating: float = Query(..., ge=1.0, le=5.0),
    communication_rating: float = Query(..., ge=1.0, le=5.0),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user_dependency)
):
    """
    Rate a completed project
    
    Only client can rate
    """
    project_service = ProjectService(db)
    project = project_service.get_project(project_id)
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    if project.client_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only client can rate the project"
        )
    
    if project.status != "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Can only rate completed projects"
        )
    
    project_service.rate_project(project_id, quality_rating, communication_rating)
    
    return {"message": "Project rated successfully"}


@router.get("/user/{user_id}", response_model=List[ProjectResponse])
async def get_user_projects(
    user_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """
    Get all projects for a specific user (as freelancer or client)
    """
    project_service = ProjectService(db)
    projects = project_service.get_user_projects(user_id, skip=skip, limit=limit)
    return projects
