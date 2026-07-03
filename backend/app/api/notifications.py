"""
Notifications API
Endpoints for managing user notifications
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel

from ..database import get_db
from ..services.auth_service import AuthService
from ..services.notification_service import NotificationService
from ..models.user import User
from ..models.notification import Notification, NotificationType, NotificationPriority
from .auth import oauth2_scheme
from datetime import datetime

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
class NotificationResponse(BaseModel):
    """Notification response schema"""
    id: int
    type: str
    priority: str
    title: str
    message: str
    link: Optional[str]
    project_id: Optional[int]
    is_read: bool
    is_archived: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class NotificationCreate(BaseModel):
    """Notification creation schema (for testing/admin)"""
    user_id: int
    type: NotificationType
    priority: NotificationPriority
    title: str
    message: str
    link: Optional[str] = None
    project_id: Optional[int] = None


class NotificationsListResponse(BaseModel):
    """Notifications list response"""
    notifications: List[NotificationResponse]
    total: int
    unread_count: int


@router.get("/notifications", response_model=NotificationsListResponse)
async def get_notifications(
    unread_only: bool = Query(False, description="Show only unread notifications"),
    limit: int = Query(50, ge=1, le=100, description="Number of notifications to return"),
    offset: int = Query(0, ge=0, description="Number of notifications to skip"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get user's notifications
    
    - **unread_only**: Filter for unread notifications only
    - **limit**: Number of notifications to return (max 100)
    - **offset**: Number of notifications to skip for pagination
    
    Returns list of notifications with total count and unread count
    """
    service = NotificationService(db)
    
    notifications = service.get_user_notifications(
        user_id=current_user.id,
        unread_only=unread_only,
        limit=limit,
        offset=offset
    )
    
    unread_count = service.get_unread_count(current_user.id)
    
    # Get total count (not just current page)
    total_query = db.query(Notification).filter_by(user_id=current_user.id)
    if unread_only:
        total_query = total_query.filter_by(is_read=False)
    total = total_query.count()
    
    return {
        "notifications": notifications,
        "total": total,
        "unread_count": unread_count
    }


@router.get("/notifications/unread-count")
async def get_unread_count(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get count of unread notifications
    
    Returns the number of unread notifications for quick badge display
    """
    service = NotificationService(db)
    count = service.get_unread_count(current_user.id)
    
    return {"unread_count": count}


@router.put("/notifications/{notification_id}/read")
async def mark_notification_as_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Mark a notification as read
    
    - **notification_id**: ID of the notification to mark as read
    """
    service = NotificationService(db)
    
    success = service.mark_as_read(notification_id, current_user.id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found"
        )
    
    return {"message": "Notification marked as read"}


@router.put("/notifications/read-all")
async def mark_all_as_read(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Mark all notifications as read
    
    Marks all unread notifications for the current user as read
    """
    service = NotificationService(db)
    
    count = service.mark_all_as_read(current_user.id)
    
    return {
        "message": f"Marked {count} notifications as read",
        "count": count
    }


@router.put("/notifications/{notification_id}/archive")
async def archive_notification(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Archive a notification
    
    - **notification_id**: ID of the notification to archive
    """
    service = NotificationService(db)
    
    success = service.archive_notification(notification_id, current_user.id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found"
        )
    
    return {"message": "Notification archived"}


@router.delete("/notifications/{notification_id}")
async def delete_notification(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete a notification
    
    - **notification_id**: ID of the notification to delete
    """
    service = NotificationService(db)
    
    success = service.delete_notification(notification_id, current_user.id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found"
        )
    
    return {"message": "Notification deleted"}


# Admin/Testing endpoint
@router.post("/notifications/create", status_code=status.HTTP_201_CREATED)
async def create_notification(
    notification_data: NotificationCreate,
    db: Session = Depends(get_db)
    # current_user: User = Depends(get_current_user)  # Add admin check in production
):
    """
    Create a notification (admin/testing only)
    
    In production, this should require admin privileges
    """
    service = NotificationService(db)
    
    notification = service.create_notification(
        user_id=notification_data.user_id,
        notification_type=notification_data.type,
        title=notification_data.title,
        message=notification_data.message,
        priority=notification_data.priority,
        link=notification_data.link,
        project_id=notification_data.project_id
    )
    
    return {
        "message": "Notification created",
        "notification_id": notification.id
    }
