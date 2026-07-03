"""
File Upload API
Endpoints for file upload, download, and management
"""

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime

from ..database import get_db
from ..services.auth_service import AuthService
from ..services.file_service import FileUploadService
from ..models.user import User
from ..models.file_upload import FileType, FileStatus
from .auth import oauth2_scheme

router = APIRouter()


async def get_current_user(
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


# Pydantic schemas
class FileUploadResponse(BaseModel):
    """File upload response schema"""
    id: int
    file_name: str
    original_name: str
    file_type: str
    file_size: int
    file_size_mb: float
    mime_type: str
    is_public: bool
    download_url: str
    created_at: datetime
    
    class Config:
        from_attributes = True


class FileListResponse(BaseModel):
    """File list response"""
    files: List[FileUploadResponse]
    total: int


class StorageStatsResponse(BaseModel):
    """Storage statistics response"""
    total_files: int
    total_size_bytes: int
    total_size_mb: float
    by_type: dict


@router.post("/files/upload", response_model=FileUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_file(
    file: UploadFile = File(...),
    file_type: FileType = Query(..., description="Type of file being uploaded"),
    project_id: Optional[int] = Query(None, description="Associated project ID"),
    description: Optional[str] = Query(None, description="File description"),
    is_public: bool = Query(False, description="Make file publicly accessible"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Upload a file
    
    - **file**: The file to upload
    - **file_type**: Type of file (project_attachment, portfolio_item, etc.)
    - **project_id**: Optional project ID to associate with
    - **description**: Optional description
    - **is_public**: Whether file should be publicly accessible
    
    Returns the uploaded file details with download URL
    """
    service = FileUploadService(db)
    
    file_upload = await service.upload_file(
        file=file,
        user_id=current_user.id,
        file_type=file_type,
        project_id=project_id,
        description=description,
        is_public=is_public
    )
    
    # Add download URL
    download_url = f"/api/files/{file_upload.id}/download"
    if not file_upload.is_public:
        download_url += f"?token={file_upload.access_token}"
    
    return {
        **file_upload.__dict__,
        "file_size_mb": file_upload.file_size_mb,
        "download_url": download_url
    }


@router.get("/files", response_model=FileListResponse)
async def get_files(
    file_type: Optional[FileType] = Query(None, description="Filter by file type"),
    project_id: Optional[int] = Query(None, description="Filter by project"),
    limit: int = Query(50, ge=1, le=100, description="Number of files to return"),
    offset: int = Query(0, ge=0, description="Number of files to skip"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get user's uploaded files
    
    - **file_type**: Optional filter by file type
    - **project_id**: Optional filter by project
    - **limit**: Number of files to return (max 100)
    - **offset**: Number of files to skip for pagination
    
    Returns list of uploaded files
    """
    service = FileUploadService(db)
    
    files = service.get_user_files(
        user_id=current_user.id,
        file_type=file_type,
        project_id=project_id,
        limit=limit,
        offset=offset
    )
    
    # Add download URLs
    files_with_urls = []
    for f in files:
        download_url = f"/api/files/{f.id}/download"
        if not f.is_public:
            download_url += f"?token={f.access_token}"
        
        files_with_urls.append({
            **f.__dict__,
            "file_size_mb": f.file_size_mb,
            "download_url": download_url
        })
    
    return {
        "files": files_with_urls,
        "total": len(files)
    }


@router.get("/files/{file_id}")
async def get_file_details(
    file_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get file details
    
    - **file_id**: ID of the file
    
    Returns file details
    """
    service = FileUploadService(db)
    
    file_upload = service.get_file(file_id, current_user.id)
    
    if not file_upload:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found or access denied"
        )
    
    download_url = f"/api/files/{file_upload.id}/download"
    if not file_upload.is_public:
        download_url += f"?token={file_upload.access_token}"
    
    return {
        **file_upload.__dict__,
        "file_size_mb": file_upload.file_size_mb,
        "download_url": download_url
    }


@router.get("/files/{file_id}/download")
async def download_file(
    file_id: int,
    token: Optional[str] = Query(None, description="Access token for private files"),
    current_user: Optional[User] = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Download a file
    
    - **file_id**: ID of the file
    - **token**: Access token (required for private files)
    
    Returns the file for download
    """
    service = FileUploadService(db)
    
    # Get file
    file_upload = service.get_file(file_id)
    
    if not file_upload:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    # Check access
    if not file_upload.is_public:
        # Need valid token or be the owner
        if current_user and current_user.id == file_upload.user_id:
            # Owner can always access
            pass
        elif token == file_upload.access_token:
            # Valid token
            pass
        else:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied"
            )
    
    # Get file path
    file_path = service.get_file_path(file_id)
    
    if not file_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found on disk"
        )
    
    # Increment download count
    service.increment_download_count(file_id)
    
    # Return file
    return FileResponse(
        path=str(file_path),
        filename=file_upload.original_name,
        media_type=file_upload.mime_type
    )


@router.delete("/files/{file_id}")
async def delete_file(
    file_id: int,
    hard_delete: bool = Query(False, description="Permanently delete file"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete a file
    
    - **file_id**: ID of the file
    - **hard_delete**: If true, permanently delete. If false, soft delete.
    
    Returns success message
    """
    service = FileUploadService(db)
    
    success = service.delete_file(file_id, current_user.id, hard_delete)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found or access denied"
        )
    
    return {
        "message": "File deleted successfully",
        "hard_deleted": hard_delete
    }


@router.get("/files/storage/stats", response_model=StorageStatsResponse)
async def get_storage_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get storage statistics for current user
    
    Returns:
    - Total number of files
    - Total storage used
    - Breakdown by file type
    """
    service = FileUploadService(db)
    
    stats = service.get_storage_stats(current_user.id)
    
    return stats


@router.get("/files/types")
async def get_file_types():
    """
    Get available file types with allowed extensions and size limits
    
    Returns list of file types with their constraints
    """
    file_types = []
    
    for file_type in FileType:
        allowed_exts = FileUploadService.ALLOWED_EXTENSIONS.get(file_type, [])
        max_size = FileUploadService.MAX_FILE_SIZES.get(file_type, 50 * 1024 * 1024)
        
        file_types.append({
            "type": file_type.value,
            "allowed_extensions": allowed_exts,
            "max_size_mb": round(max_size / (1024 * 1024), 1)
        })
    
    return {"file_types": file_types}
