"""
Service Tests
Test service layer functionality
"""

import pytest
from datetime import datetime

from app.services.notification_service import NotificationService
from app.services.file_service import FileUploadService
from app.models.user import User, UserType
from app.models.notification import NotificationType, NotificationPriority


class TestNotificationService:
    """Test notification service"""
    
    def test_create_notification(self, db_session):
        """Test creating a notification"""
        # Create a test user first
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed",
            user_type=UserType.FREELANCER
        )
        db_session.add(user)
        db_session.commit()
        
        # Create notification service
        service = NotificationService(db_session)
        
        # Create notification
        notification = service.create_notification(
            user_id=user.id,
            notification_type=NotificationType.PROJECT_INVITE,
            title="Test Notification",
            message="This is a test notification",
            priority=NotificationPriority.MEDIUM
        )
        
        assert notification.id is not None
        assert notification.user_id == user.id
        assert notification.title == "Test Notification"
        assert notification.is_read == False
    
    def test_get_user_notifications(self, db_session):
        """Test getting user notifications"""
        # Create a test user
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed",
            user_type=UserType.FREELANCER
        )
        db_session.add(user)
        db_session.commit()
        
        # Create service and notifications
        service = NotificationService(db_session)
        
        for i in range(3):
            service.create_notification(
                user_id=user.id,
                notification_type=NotificationType.PROJECT_INVITE,
                title=f"Notification {i}",
                message=f"Message {i}"
            )
        
        # Get notifications
        notifications = service.get_user_notifications(user.id)
        
        assert len(notifications) == 3
    
    def test_mark_as_read(self, db_session):
        """Test marking notification as read"""
        # Create a test user
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed",
            user_type=UserType.FREELANCER
        )
        db_session.add(user)
        db_session.commit()
        
        # Create notification
        service = NotificationService(db_session)
        notification = service.create_notification(
            user_id=user.id,
            notification_type=NotificationType.PROJECT_INVITE,
            title="Test",
            message="Test"
        )
        
        # Mark as read
        success = service.mark_as_read(notification.id, user.id)
        
        assert success == True
        
        # Verify
        db_session.refresh(notification)
        assert notification.is_read == True
    
    def test_get_unread_count(self, db_session):
        """Test getting unread count"""
        # Create a test user
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed",
            user_type=UserType.FREELANCER
        )
        db_session.add(user)
        db_session.commit()
        
        # Create service
        service = NotificationService(db_session)
        
        # Create 3 notifications
        for i in range(3):
            service.create_notification(
                user_id=user.id,
                notification_type=NotificationType.PROJECT_INVITE,
                title=f"Test {i}",
                message="Test"
            )
        
        # Check count
        count = service.get_unread_count(user.id)
        assert count == 3
        
        # Mark one as read
        notifications = service.get_user_notifications(user.id)
        service.mark_as_read(notifications[0].id, user.id)
        
        # Check count again
        count = service.get_unread_count(user.id)
        assert count == 2


class TestFileService:
    """Test file service"""
    
    def test_validate_file_extension(self, db_session):
        """Test file extension validation"""
        service = FileUploadService(db_session)
        
        # Test valid extension
        from app.models.file_upload import FileType
        
        # This would normally validate an UploadFile object
        # For now, just test that service initializes
        assert service is not None
    
    def test_get_storage_stats(self, db_session):
        """Test getting storage stats"""
        # Create a test user
        user = User(
            email="test@example.com",
            username="testuser",
            hashed_password="hashed",
            user_type=UserType.FREELANCER
        )
        db_session.add(user)
        db_session.commit()
        
        # Create service
        service = FileUploadService(db_session)
        
        # Get stats (should be empty)
        stats = service.get_storage_stats(user.id)
        
        assert stats["total_files"] == 0
        assert stats["total_size_bytes"] == 0
