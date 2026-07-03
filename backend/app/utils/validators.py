"""
Validators
Input validation utilities
"""

import re
from typing import Optional


def validate_email(email: str) -> bool:
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def validate_username(username: str) -> tuple[bool, Optional[str]]:
    """
    Validate username
    Returns (is_valid, error_message)
    """
    if len(username) < 3:
        return False, "Username must be at least 3 characters"
    
    if len(username) > 50:
        return False, "Username must be less than 50 characters"
    
    if not re.match(r'^[a-zA-Z0-9_-]+$', username):
        return False, "Username can only contain letters, numbers, hyphens, and underscores"
    
    return True, None


def validate_password_strength(password: str) -> tuple[bool, list[str]]:
    """
    Validate password strength
    Returns (is_valid, list_of_issues)
    """
    issues = []
    
    if len(password) < 8:
        issues.append("Password must be at least 8 characters")
    
    if not any(char.isdigit() for char in password):
        issues.append("Password must contain at least one digit")
    
    if not any(char.isupper() for char in password):
        issues.append("Password must contain at least one uppercase letter")
    
    if not any(char.islower() for char in password):
        issues.append("Password must contain at least one lowercase letter")
    
    return len(issues) == 0, issues


def validate_project_value(value: float) -> tuple[bool, Optional[str]]:
    """Validate project value"""
    if value < 0:
        return False, "Project value cannot be negative"
    
    if value > 1000000:
        return False, "Project value cannot exceed $1,000,000"
    
    return True, None


def validate_rating(rating: float) -> tuple[bool, Optional[str]]:
    """Validate rating (1-5 scale)"""
    if rating < 1.0 or rating > 5.0:
        return False, "Rating must be between 1.0 and 5.0"
    
    return True, None


def validate_trust_score(score: float) -> tuple[bool, Optional[str]]:
    """Validate trust score (0-100 scale)"""
    if score < 0 or score > 100:
        return False, "Trust score must be between 0 and 100"
    
    return True, None


def sanitize_input(text: str, max_length: int = 1000) -> str:
    """
    Sanitize user input
    Removes potentially dangerous characters
    """
    # Remove null bytes
    text = text.replace('\x00', '')
    
    # Trim to max length
    text = text[:max_length]
    
    # Remove leading/trailing whitespace
    text = text.strip()
    
    return text


def validate_user_type(user_type: str) -> bool:
    """Validate user type"""
    return user_type in ["freelancer", "client"]


def validate_project_status(status: str) -> bool:
    """Validate project status"""
    valid_statuses = ["pending", "in_progress", "completed", "disputed", "cancelled"]
    return status in valid_statuses
