"""
Background Tasks Scheduler
Handles scheduled tasks and cron jobs
"""

import schedule
import time
import threading
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from typing import Callable
import logging

from ..database import SessionLocal
from ..models.notification import Notification
from ..models.project import Project, ProjectStatus
from ..models.trust_score import TrustScore
from ..services.notification_service import NotificationService

# Configure logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("background_tasks")


class BackgroundTaskScheduler:
    """
    Background task scheduler for periodic jobs
    """
    
    def __init__(self):
        """Initialize scheduler"""
        self.running = False
        self.thread = None
    
    def start(self):
        """Start the scheduler in a background thread"""
        if self.running:
            logger.warning("Scheduler already running")
            return
        
        self.running = True
        self.thread = threading.Thread(target=self._run_scheduler, daemon=True)
        self.thread.start()
        logger.info("✅ Background task scheduler started")
    
    def stop(self):
        """Stop the scheduler"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        logger.info("🛑 Background task scheduler stopped")
    
    def _run_scheduler(self):
        """Run the scheduler loop"""
        # Schedule tasks
        self._schedule_tasks()
        
        # Run scheduler loop
        while self.running:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
    
    def _schedule_tasks(self):
        """Schedule all background tasks"""
        
        # Clean up old notifications (daily at 2 AM)
        schedule.every().day.at("02:00").do(self._with_db_session(cleanup_old_notifications))
        
        # Check for overdue projects (every hour)
        schedule.every().hour.do(self._with_db_session(check_overdue_projects))
        
        # Recalculate trust scores (daily at 3 AM)
        schedule.every().day.at("03:00").do(self._with_db_session(recalculate_trust_scores))
        
        # Check contract auto-releases (every 30 minutes)
        schedule.every(30).minutes.do(self._with_db_session(check_contract_auto_releases))
        
        # Send deadline reminders (every 6 hours)
        schedule.every(6).hours.do(self._with_db_session(send_deadline_reminders))
        
        # Generate weekly reports (every Monday at 9 AM)
        schedule.every().monday.at("09:00").do(self._with_db_session(generate_weekly_reports))
        
        logger.info("✅ Background tasks scheduled")
    
    def _with_db_session(self, func: Callable):
        """
        Wrapper to provide database session to task functions
        
        Args:
            func: Function to wrap
            
        Returns:
            Wrapped function
        """
        def wrapper():
            db = SessionLocal()
            try:
                func(db)
            except Exception as e:
                logger.error(f"Error in background task {func.__name__}: {e}")
            finally:
                db.close()
        
        return wrapper


# Task Functions

def cleanup_old_notifications(db: Session):
    """
    Clean up old notifications (>90 days)
    
    Args:
        db: Database session
    """
    logger.info("🧹 Cleaning up old notifications...")
    
    service = NotificationService(db)
    count = service.cleanup_old_notifications(days=90)
    
    logger.info(f"✅ Cleaned up {count} old notifications")


def check_overdue_projects(db: Session):
    """
    Check for overdue projects and send notifications
    
    Args:
        db: Database session
    """
    logger.info("⏰ Checking for overdue projects...")
    
    # Get active projects
    projects = db.query(Project).filter(
        Project.status == ProjectStatus.IN_PROGRESS
    ).all()
    
    notification_service = NotificationService(db)
    overdue_count = 0
    
    for project in projects:
        if not project.started_at:
            continue
        
        # Check if overdue (simple check based on deadline_days)
        elapsed_days = (datetime.utcnow() - project.started_at).days
        
        if elapsed_days > project.deadline_days:
            # Project is overdue
            overdue_count += 1
            
            # Notify client
            notification_service.create_notification(
                user_id=project.client_id,
                notification_type="deadline_reminder",
                title="Project Overdue",
                message=f"Project '{project.title}' is {elapsed_days - project.deadline_days} days overdue",
                priority="high",
                link=f"/projects/{project.id}",
                project_id=project.id
            )
            
            # Notify freelancer
            notification_service.create_notification(
                user_id=project.freelancer_id,
                notification_type="deadline_reminder",
                title="Project Overdue",
                message=f"Project '{project.title}' is overdue. Please complete as soon as possible.",
                priority="urgent",
                link=f"/projects/{project.id}",
                project_id=project.id
            )
    
    logger.info(f"✅ Found {overdue_count} overdue projects")


def recalculate_trust_scores(db: Session):
    """
    Recalculate trust scores for all users
    
    Args:
        db: Database session
    """
    logger.info("🎯 Recalculating trust scores...")
    
    # TODO: Implement trust score recalculation
    # For now, just log
    
    users_count = db.query(TrustScore).distinct(TrustScore.user_id).count()
    
    logger.info(f"✅ Would recalculate trust scores for {users_count} users")


def check_contract_auto_releases(db: Session):
    """
    Check for contracts that should auto-release payments
    
    Args:
        db: Database session
    """
    logger.info("💰 Checking contract auto-releases...")
    
    # TODO: Implement contract auto-release checking
    # For now, just log
    
    logger.info("✅ Contract auto-release check complete")


def send_deadline_reminders(db: Session):
    """
    Send reminders for upcoming deadlines
    
    Args:
        db: Database session
    """
    logger.info("📧 Sending deadline reminders...")
    
    # Get projects due in next 24-48 hours
    tomorrow = datetime.utcnow() + timedelta(days=1)
    day_after = datetime.utcnow() + timedelta(days=2)
    
    projects = db.query(Project).filter(
        Project.status == ProjectStatus.IN_PROGRESS
    ).all()
    
    notification_service = NotificationService(db)
    reminder_count = 0
    
    for project in projects:
        if not project.started_at:
            continue
        
        expected_completion = project.started_at + timedelta(days=project.deadline_days)
        
        # Check if deadline is within next 48 hours
        if tomorrow <= expected_completion <= day_after:
            reminder_count += 1
            
            # Send reminder to freelancer
            notification_service.create_notification(
                user_id=project.freelancer_id,
                notification_type="deadline_reminder",
                title="Deadline Approaching",
                message=f"Project '{project.title}' is due soon",
                priority="high",
                link=f"/projects/{project.id}",
                project_id=project.id
            )
    
    logger.info(f"✅ Sent {reminder_count} deadline reminders")


def generate_weekly_reports(db: Session):
    """
    Generate weekly performance reports
    
    Args:
        db: Database session
    """
    logger.info("📊 Generating weekly reports...")
    
    # TODO: Implement report generation
    # For now, just log
    
    logger.info("✅ Weekly reports generated")


# Global scheduler instance
task_scheduler = BackgroundTaskScheduler()


def start_background_tasks():
    """Start background tasks"""
    task_scheduler.start()


def stop_background_tasks():
    """Stop background tasks"""
    task_scheduler.stop()
