"""
Database Models Package
"""

from .user import User, UserType
from .project import Project, ProjectStatus
from .trust_score import TrustScore
from .communication import Communication
from .notification import Notification, NotificationType, NotificationPriority
from .file_upload import FileUpload, FileType, FileStatus
from .activity_log import ActivityLog, ActivityType
from .smart_contract import Contract, ContractStatusEnum, ContractTypeEnum, Milestone

# Alias for backwards compatibility
SmartContract = Contract

__all__ = [
    "User",
    "UserType",
    "Project",
    "ProjectStatus",
    "TrustScore",
    "Communication",
    "Notification",
    "NotificationType",
    "NotificationPriority",
    "FileUpload",
    "FileType",
    "FileStatus",
    "ActivityLog",
    "ActivityType",
    "Contract",
    "SmartContract",
    "ContractStatusEnum",
    "ContractTypeEnum",
    "Milestone",
]
