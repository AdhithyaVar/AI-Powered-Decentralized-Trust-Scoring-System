"""
File Upload Database Model
For managing project attachments and documents
"""

from sqlalchemy import Column, Integer, String, BigInteger, Boolean, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from ..database import Base


class FileType(str, enum.Enum):
    """File type enumeration"""
    PROJECT_ATTACHMENT = "project_attachment"
    PORTFOLIO_ITEM = "portfolio_item"
    PROFILE_PICTURE = "profile_picture"
    CONTRACT_DOCUMENT = "contract_document"
    DISPUTE_EVIDENCE = "dispute_evidence"
    MILESTONE_DELIVERABLE = "milestone_deliverable"
    COMMUNICATION_ATTACHMENT = "communication_attachment"


class FileStatus(str, enum.Enum):
    """File upload status"""
    UPLOADING = "uploading"
    PROCESSING = "processing"
    AVAILABLE = "available"
    FAILED = "failed"
    DELETED = "deleted"


class FileUpload(Base):
    """File upload model for managing files"""
    
    __tablename__ = "file_uploads"
    
    # Primary Key
    id = Column(Integer, primary_key=True, index=True)
    
    # Foreign Keys
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True, index=True)
    
    # File Details
    file_name = Column(String, nullable=False)
    original_name = Column(String, nullable=False)
    file_type = Column(
        Enum(FileType, native_enum=False, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
        index=True
    )
    mime_type = Column(String, nullable=False)
    file_extension = Column(String, nullable=False)
    
    # File Storage
    file_path = Column(String, nullable=False)  # Local path or cloud path
    file_size = Column(BigInteger, nullable=False)  # Size in bytes
    
    # IPFS Integration
    ipfs_hash = Column(String, nullable=True, unique=True, index=True)
    ipfs_pinned = Column(Boolean, default=False)
    
    # Cloud Storage
    cloud_storage_url = Column(String, nullable=True)
    cloud_storage_provider = Column(String, nullable=True)  # AWS, Azure, GCP
    
    # Status
    status = Column(
        Enum(FileStatus, native_enum=False, values_callable=lambda x: [e.value for e in x]),
        default=FileStatus.AVAILABLE,
        index=True
    )
    
    # Security
    is_public = Column(Boolean, default=False)
    access_token = Column(String, nullable=True)  # For private file access
    
    # Metadata
    description = Column(String, nullable=True)
    tags = Column(String, nullable=True)  # Comma-separated tags
    
    # Virus Scan
    virus_scanned = Column(Boolean, default=False)
    virus_scan_result = Column(String, nullable=True)
    
    # Download Tracking
    download_count = Column(Integer, default=0)
    last_downloaded_at = Column(DateTime(timezone=True), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    deleted_at = Column(DateTime(timezone=True), nullable=True)  # Soft delete
    
    # Relationships
    user = relationship("User", back_populates="uploads")
    project = relationship("Project", backref="files")
    
    def __repr__(self):
        return f"<FileUpload(id={self.id}, name={self.file_name}, type={self.file_type})>"
    
    @property
    def file_size_mb(self):
        """Get file size in MB"""
        return round(self.file_size / (1024 * 1024), 2)
    
    @property
    def is_image(self):
        """Check if file is an image"""
        image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.svg', '.webp']
        return self.file_extension.lower() in image_extensions
    
    @property
    def is_document(self):
        """Check if file is a document"""
        doc_extensions = ['.pdf', '.doc', '.docx', '.txt', '.rtf', '.odt']
        return self.file_extension.lower() in doc_extensions
    
    def soft_delete(self):
        """Soft delete the file"""
        self.status = FileStatus.DELETED
        self.deleted_at = func.now()
