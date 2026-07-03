"""
File Upload Service
Handles file uploads, validation, storage, and management
"""

import os
import uuid
import hashlib
from pathlib import Path
from typing import Optional, List, BinaryIO
from datetime import datetime
from sqlalchemy.orm import Session
from fastapi import UploadFile, HTTPException, status

from ..models.file_upload import FileUpload, FileType, FileStatus
from ..models.user import User
from ..config import settings


class FileUploadService:
    """Service for managing file uploads"""
    
    # Allowed file extensions by type
    ALLOWED_EXTENSIONS = {
        FileType.PROJECT_ATTACHMENT: ['.pdf', '.doc', '.docx', '.txt', '.zip', '.rar'],
        FileType.PORTFOLIO_ITEM: ['.pdf', '.jpg', '.jpeg', '.png', '.gif', '.mp4', '.mov'],
        FileType.PROFILE_PICTURE: ['.jpg', '.jpeg', '.png', '.gif', '.webp'],
        FileType.CONTRACT_DOCUMENT: ['.pdf', '.doc', '.docx'],
        FileType.DISPUTE_EVIDENCE: ['.pdf', '.jpg', '.jpeg', '.png', '.doc', '.docx', '.zip'],
        FileType.MILESTONE_DELIVERABLE: ['.pdf', '.zip', '.rar', '.jpg', '.jpeg', '.png'],
        FileType.COMMUNICATION_ATTACHMENT: ['.pdf', '.jpg', '.jpeg', '.png', '.doc', '.docx', '.txt']
    }
    
    # Maximum file sizes (in bytes)
    MAX_FILE_SIZES = {
        FileType.PROJECT_ATTACHMENT: 50 * 1024 * 1024,  # 50 MB
        FileType.PORTFOLIO_ITEM: 100 * 1024 * 1024,     # 100 MB
        FileType.PROFILE_PICTURE: 5 * 1024 * 1024,      # 5 MB
        FileType.CONTRACT_DOCUMENT: 20 * 1024 * 1024,   # 20 MB
        FileType.DISPUTE_EVIDENCE: 50 * 1024 * 1024,    # 50 MB
        FileType.MILESTONE_DELIVERABLE: 100 * 1024 * 1024, # 100 MB
        FileType.COMMUNICATION_ATTACHMENT: 25 * 1024 * 1024 # 25 MB
    }
    
    def __init__(self, db: Session, upload_dir: str = "./uploads"):
        """
        Initialize file upload service
        
        Args:
            db: Database session
            upload_dir: Base directory for file uploads
        """
        self.db = db
        self.upload_dir = Path(upload_dir)
        self._ensure_upload_directory()
    
    def _ensure_upload_directory(self):
        """Create upload directory if it doesn't exist"""
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories for each file type
        for file_type in FileType:
            subdir = self.upload_dir / file_type.value
            subdir.mkdir(exist_ok=True)
    
    def validate_file(
        self,
        file: UploadFile,
        file_type: FileType,
        user_id: int
    ) -> dict:
        """
        Validate file before upload
        
        Args:
            file: Uploaded file
            file_type: Type of file
            user_id: User uploading the file
            
        Returns:
            Validation result with details
            
        Raises:
            HTTPException: If validation fails
        """
        # Check if file exists
        if not file or not file.filename:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No file provided"
            )
        
        # Get file extension
        file_extension = Path(file.filename).suffix.lower()
        
        # Check allowed extensions
        allowed_exts = self.ALLOWED_EXTENSIONS.get(file_type, [])
        if file_extension not in allowed_exts:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File type {file_extension} not allowed. Allowed types: {', '.join(allowed_exts)}"
            )
        
        # Check file size (if we can get it)
        max_size = self.MAX_FILE_SIZES.get(file_type, 50 * 1024 * 1024)
        
        # Note: file.size might not always be available
        # We'll check during actual upload
        
        return {
            "valid": True,
            "filename": file.filename,
            "extension": file_extension,
            "max_size": max_size
        }
    
    async def upload_file(
        self,
        file: UploadFile,
        user_id: int,
        file_type: FileType,
        project_id: Optional[int] = None,
        description: Optional[str] = None,
        is_public: bool = False
    ) -> FileUpload:
        """
        Upload a file
        
        Args:
            file: File to upload
            user_id: User ID
            file_type: Type of file
            project_id: Optional project ID
            description: Optional description
            is_public: Whether file is publicly accessible
            
        Returns:
            FileUpload record
            
        Raises:
            HTTPException: If upload fails
        """
        # Validate file
        validation = self.validate_file(file, file_type, user_id)
        
        # Generate unique filename
        file_extension = validation["extension"]
        unique_id = uuid.uuid4().hex
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        new_filename = f"{timestamp}_{unique_id}{file_extension}"
        
        # Determine save path
        subdirectory = self.upload_dir / file_type.value
        file_path = subdirectory / new_filename
        
        # Read and save file
        try:
            contents = await file.read()
            file_size = len(contents)
            
            # Check file size
            max_size = validation["max_size"]
            if file_size > max_size:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"File too large. Maximum size: {max_size / (1024*1024):.1f} MB"
                )
            
            # Save file
            with open(file_path, "wb") as f:
                f.write(contents)
            
            # Calculate file hash for integrity
            file_hash = hashlib.sha256(contents).hexdigest()
            
            # Create database record
            file_upload = FileUpload(
                user_id=user_id,
                project_id=project_id,
                file_name=new_filename,
                original_name=file.filename,
                file_type=file_type,
                mime_type=file.content_type or "application/octet-stream",
                file_extension=file_extension,
                file_path=str(file_path),
                file_size=file_size,
                status=FileStatus.AVAILABLE,
                is_public=is_public,
                description=description,
                access_token=uuid.uuid4().hex if not is_public else None
            )
            
            self.db.add(file_upload)
            self.db.commit()
            self.db.refresh(file_upload)
            
            return file_upload
            
        except HTTPException:
            # Re-raise HTTP exceptions
            raise
        except Exception as e:
            # Clean up file if database operation fails
            if file_path.exists():
                file_path.unlink()
            
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"File upload failed: {str(e)}"
            )
    
    def get_file(self, file_id: int, user_id: Optional[int] = None) -> Optional[FileUpload]:
        """
        Get file record
        
        Args:
            file_id: File ID
            user_id: Optional user ID for access check
            
        Returns:
            FileUpload record or None
        """
        query = self.db.query(FileUpload).filter(FileUpload.id == file_id)
        
        # If user_id provided, check access
        if user_id is not None:
            query = query.filter(
                (FileUpload.user_id == user_id) | (FileUpload.is_public == True)
            )
        
        return query.first()
    
    def get_user_files(
        self,
        user_id: int,
        file_type: Optional[FileType] = None,
        project_id: Optional[int] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[FileUpload]:
        """
        Get files for a user
        
        Args:
            user_id: User ID
            file_type: Optional file type filter
            project_id: Optional project filter
            limit: Maximum files to return
            offset: Offset for pagination
            
        Returns:
            List of FileUpload records
        """
        query = self.db.query(FileUpload).filter(
            FileUpload.user_id == user_id,
            FileUpload.status != FileStatus.DELETED
        )
        
        if file_type:
            query = query.filter(FileUpload.file_type == file_type)
        
        if project_id:
            query = query.filter(FileUpload.project_id == project_id)
        
        query = query.order_by(FileUpload.created_at.desc())
        query = query.limit(limit).offset(offset)
        
        return query.all()
    
    def delete_file(self, file_id: int, user_id: int, hard_delete: bool = False) -> bool:
        """
        Delete a file
        
        Args:
            file_id: File ID
            user_id: User ID (for access check)
            hard_delete: If True, permanently delete. If False, soft delete.
            
        Returns:
            True if successful
        """
        file_upload = self.db.query(FileUpload).filter(
            FileUpload.id == file_id,
            FileUpload.user_id == user_id
        ).first()
        
        if not file_upload:
            return False
        
        if hard_delete:
            # Delete physical file
            file_path = Path(file_upload.file_path)
            if file_path.exists():
                file_path.unlink()
            
            # Delete database record
            self.db.delete(file_upload)
        else:
            # Soft delete
            file_upload.soft_delete()
        
        self.db.commit()
        return True
    
    def get_file_path(self, file_id: int, user_id: Optional[int] = None) -> Optional[Path]:
        """
        Get physical file path
        
        Args:
            file_id: File ID
            user_id: Optional user ID for access check
            
        Returns:
            Path to file or None
        """
        file_upload = self.get_file(file_id, user_id)
        
        if not file_upload:
            return None
        
        file_path = Path(file_upload.file_path)
        
        if not file_path.exists():
            return None
        
        return file_path
    
    def increment_download_count(self, file_id: int):
        """
        Increment download counter
        
        Args:
            file_id: File ID
        """
        file_upload = self.db.query(FileUpload).filter(FileUpload.id == file_id).first()
        
        if file_upload:
            file_upload.download_count += 1
            file_upload.last_downloaded_at = datetime.utcnow()
            self.db.commit()
    
    def get_storage_stats(self, user_id: int) -> dict:
        """
        Get storage statistics for a user
        
        Args:
            user_id: User ID
            
        Returns:
            Storage statistics
        """
        files = self.db.query(FileUpload).filter(
            FileUpload.user_id == user_id,
            FileUpload.status != FileStatus.DELETED
        ).all()
        
        total_size = sum(f.file_size for f in files)
        file_count = len(files)
        
        by_type = {}
        for file in files:
            file_type = file.file_type.value
            if file_type not in by_type:
                by_type[file_type] = {"count": 0, "size": 0}
            by_type[file_type]["count"] += 1
            by_type[file_type]["size"] += file.file_size
        
        return {
            "total_files": file_count,
            "total_size_bytes": total_size,
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "by_type": by_type
        }
