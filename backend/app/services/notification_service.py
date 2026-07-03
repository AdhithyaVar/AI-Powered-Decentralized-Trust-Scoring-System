"""
Notification Service
Handles creating and sending notifications to users
"""

from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta

from ..models.notification import Notification, NotificationType, NotificationPriority
from ..models.user import User


class NotificationService:
    """Service for managing notifications"""
    
    def __init__(self, db: Session):
        """
        Initialize notification service
        
        Args:
            db: Database session
        """
        self.db = db
    
    def create_notification(
        self,
        user_id: int,
        notification_type: NotificationType,
        title: str,
        message: str,
        priority: NotificationPriority = NotificationPriority.MEDIUM,
        link: Optional[str] = None,
        project_id: Optional[int] = None,
        contract_id: Optional[str] = None,
        send_email: bool = False
    ) -> Notification:
        """
        Create a new notification
        
        Args:
            user_id: User ID to notify
            notification_type: Type of notification
            title: Notification title
            message: Notification message
            priority: Priority level
            link: Optional link to resource
            project_id: Optional related project ID
            contract_id: Optional related contract ID
            send_email: Whether to send email notification
            
        Returns:
            Created notification
        """
        notification = Notification(
            user_id=user_id,
            type=notification_type,
            priority=priority,
            title=title,
            message=message,
            link=link,
            project_id=project_id,
            contract_id=contract_id
        )
        
        self.db.add(notification)
        self.db.commit()
        self.db.refresh(notification)
        
        # TODO: Send email if requested
        if send_email:
            self._send_email_notification(notification)
        
        return notification
    
    def get_user_notifications(
        self,
        user_id: int,
        unread_only: bool = False,
        limit: int = 50,
        offset: int = 0
    ) -> List[Notification]:
        """
        Get notifications for a user
        
        Args:
            user_id: User ID
            unread_only: Return only unread notifications
            limit: Maximum notifications to return
            offset: Offset for pagination
            
        Returns:
            List of notifications
        """
        query = self.db.query(Notification).filter(
            Notification.user_id == user_id,
            Notification.is_archived == False
        )
        
        if unread_only:
            query = query.filter(Notification.is_read == False)
        
        query = query.order_by(Notification.created_at.desc())
        query = query.limit(limit).offset(offset)
        
        return query.all()
    
    def mark_as_read(self, notification_id: int, user_id: int) -> bool:
        """
        Mark notification as read
        
        Args:
            notification_id: Notification ID
            user_id: User ID (for security check)
            
        Returns:
            True if successful
        """
        notification = self.db.query(Notification).filter(
            Notification.id == notification_id,
            Notification.user_id == user_id
        ).first()
        
        if not notification:
            return False
        
        notification.mark_as_read()
        self.db.commit()
        
        return True
    
    def mark_all_as_read(self, user_id: int) -> int:
        """
        Mark all notifications as read for a user
        
        Args:
            user_id: User ID
            
        Returns:
            Number of notifications marked as read
        """
        count = self.db.query(Notification).filter(
            Notification.user_id == user_id,
            Notification.is_read == False
        ).update({
            "is_read": True,
            "read_at": datetime.utcnow()
        })
        
        self.db.commit()
        
        return count
    
    def archive_notification(self, notification_id: int, user_id: int) -> bool:
        """
        Archive a notification
        
        Args:
            notification_id: Notification ID
            user_id: User ID (for security check)
            
        Returns:
            True if successful
        """
        notification = self.db.query(Notification).filter(
            Notification.id == notification_id,
            Notification.user_id == user_id
        ).first()
        
        if not notification:
            return False
        
        notification.archive()
        self.db.commit()
        
        return True
    
    def delete_notification(self, notification_id: int, user_id: int) -> bool:
        """
        Delete a notification
        
        Args:
            notification_id: Notification ID
            user_id: User ID (for security check)
            
        Returns:
            True if successful
        """
        notification = self.db.query(Notification).filter(
            Notification.id == notification_id,
            Notification.user_id == user_id
        ).first()
        
        if not notification:
            return False
        
        self.db.delete(notification)
        self.db.commit()
        
        return True
    
    def get_unread_count(self, user_id: int) -> int:
        """
        Get count of unread notifications
        
        Args:
            user_id: User ID
            
        Returns:
            Count of unread notifications
        """
        return self.db.query(Notification).filter(
            Notification.user_id == user_id,
            Notification.is_read == False,
            Notification.is_archived == False
        ).count()
    
    def cleanup_old_notifications(self, days: int = 90) -> int:
        """
        Delete notifications older than specified days
        
        Args:
            days: Number of days to keep
            
        Returns:
            Number of notifications deleted
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        count = self.db.query(Notification).filter(
            Notification.created_at < cutoff_date,
            Notification.is_archived == True
        ).delete()
        
        self.db.commit()
        
        return count
    
    def _send_email_notification(self, notification: Notification):
        """
        Send email notification (placeholder)
        
        Args:
            notification: Notification object
        """
        # TODO: Implement email sending
        # For now, just mark as email sent
        notification.email_sent = True
        notification.email_sent_at = datetime.utcnow()
        self.db.commit()
    
    # Convenience methods for common notifications
    
    def notify_project_invite(self, freelancer_id: int, project_id: int, client_name: str):
        """Notify freelancer of project invite"""
        return self.create_notification(
            user_id=freelancer_id,
            notification_type=NotificationType.PROJECT_INVITE,
            title="New Project Invitation",
            message=f"{client_name} has invited you to work on a project",
            priority=NotificationPriority.HIGH,
            link=f"/projects/{project_id}",
            project_id=project_id,
            send_email=True
        )
    
    def notify_project_started(self, client_id: int, project_id: int, freelancer_name: str):
        """Notify client that project has started"""
        return self.create_notification(
            user_id=client_id,
            notification_type=NotificationType.PROJECT_STARTED,
            title="Project Started",
            message=f"{freelancer_name} has started working on your project",
            priority=NotificationPriority.MEDIUM,
            link=f"/projects/{project_id}",
            project_id=project_id
        )
    
    def notify_project_completed(self, client_id: int, project_id: int):
        """Notify client of project completion"""
        return self.create_notification(
            user_id=client_id,
            notification_type=NotificationType.PROJECT_COMPLETED,
            title="Project Completed",
            message="Your project has been completed. Please review and approve.",
            priority=NotificationPriority.HIGH,
            link=f"/projects/{project_id}",
            project_id=project_id,
            send_email=True
        )
    
    def notify_payment_received(self, freelancer_id: int, amount: float, project_id: int):
        """Notify freelancer of payment received"""
        return self.create_notification(
            user_id=freelancer_id,
            notification_type=NotificationType.PAYMENT_RECEIVED,
            title="Payment Received",
            message=f"You've received a payment of ${amount:.2f}",
            priority=NotificationPriority.HIGH,
            link=f"/projects/{project_id}",
            project_id=project_id,
            send_email=True
        )
    
    def notify_dispute_raised(self, user_id: int, project_id: int):
        """Notify user of dispute"""
        return self.create_notification(
            user_id=user_id,
            notification_type=NotificationType.DISPUTE_RAISED,
            title="Dispute Raised",
            message="A dispute has been raised on your project",
            priority=NotificationPriority.URGENT,
            link=f"/projects/{project_id}/dispute",
            project_id=project_id,
            send_email=True
        )
    
    def notify_trust_score_updated(self, user_id: int, new_score: float):
        """Notify user of trust score update"""
        return self.create_notification(
            user_id=user_id,
            notification_type=NotificationType.TRUST_SCORE_UPDATED,
            title="Trust Score Updated",
            message=f"Your trust score has been updated to {new_score:.1f}",
            priority=NotificationPriority.LOW,
            link="/profile/trust-score"
        )
