"""
User Service
Business logic for user operations
"""

from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from ..models.user import User
from ..schemas.user import UserUpdate


class UserService:
    """User service"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_user(self, user_id: int) -> Optional[User]:
        """Get user by ID"""
        return self.db.query(User).filter(User.id == user_id).first()
    
    def get_user_by_username(self, username: str) -> Optional[User]:
        """Get user by username"""
        return self.db.query(User).filter(User.username == username).first()
    
    def get_users(
        self,
        skip: int = 0,
        limit: int = 100,
        user_type: Optional[str] = None
    ) -> List[User]:
        """Get list of users"""
        query = self.db.query(User)
        
        if user_type:
            query = query.filter(User.user_type == user_type)
        
        return query.offset(skip).limit(limit).all()
    
    def update_user(self, user_id: int, user_update: UserUpdate) -> Optional[User]:
        """Update user profile"""
        user = self.get_user(user_id)
        
        if not user:
            return None
        
        update_data = user_update.dict(exclude_unset=True)
        for key, value in update_data.items():
            setattr(user, key, value)
        
        self.db.commit()
        self.db.refresh(user)
        
        return user
    
    def deactivate_user(self, user_id: int) -> bool:
        """Deactivate user account"""
        user = self.get_user(user_id)
        
        if not user:
            return False
        
        user.is_active = False
        self.db.commit()
        
        return True
    
    def get_user_statistics(self, user_id: int) -> Optional[dict]:
        """Get user statistics"""
        user = self.get_user(user_id)
        
        if not user:
            return None
        
        return {
            "user_id": user.id,
            "username": user.username,
            "user_type": user.user_type,
            "total_projects": user.total_projects,
            "completed_projects": user.completed_projects,
            "completion_rate": user.completed_projects / user.total_projects if user.total_projects > 0 else 0,
            "avg_rating": user.avg_rating,
            "response_time_hours": user.response_time_hours,
            "profile_completeness": user.profile_completeness,
            "is_verified": user.is_verified,
            "account_age_days": (datetime.utcnow() - user.created_at).days
        }
