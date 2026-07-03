"""
Helper Functions
General utility functions
"""

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
import hashlib
import json


def calculate_percentage(part: float, whole: float) -> float:
    """Calculate percentage safely"""
    if whole == 0:
        return 0.0
    return (part / whole) * 100


def format_currency(amount: float, currency: str = "USD") -> str:
    """Format amount as currency"""
    symbols = {
        "USD": "$",
        "EUR": "€",
        "GBP": "£"
    }
    symbol = symbols.get(currency, "$")
    return f"{symbol}{amount:,.2f}"


def calculate_days_between(start_date: datetime, end_date: datetime) -> int:
    """Calculate days between two dates"""
    return (end_date - start_date).days


def is_recent(date: datetime, days: int = 30) -> bool:
    """Check if date is recent (within specified days)"""
    return (datetime.utcnow() - date).days <= days


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate text to max length"""
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix


def generate_hash(data: str) -> str:
    """Generate SHA-256 hash of data"""
    return hashlib.sha256(data.encode()).hexdigest()


def dict_to_json(data: Dict[str, Any]) -> str:
    """Convert dictionary to JSON string"""
    return json.dumps(data, default=str)


def json_to_dict(json_str: str) -> Dict[str, Any]:
    """Convert JSON string to dictionary"""
    try:
        return json.loads(json_str)
    except json.JSONDecodeError:
        return {}


def calculate_average(numbers: List[float]) -> float:
    """Calculate average of list of numbers"""
    if not numbers:
        return 0.0
    return sum(numbers) / len(numbers)


def calculate_median(numbers: List[float]) -> float:
    """Calculate median of list of numbers"""
    if not numbers:
        return 0.0
    
    sorted_numbers = sorted(numbers)
    n = len(sorted_numbers)
    
    if n % 2 == 0:
        return (sorted_numbers[n//2 - 1] + sorted_numbers[n//2]) / 2
    else:
        return sorted_numbers[n//2]


def paginate(items: List[Any], page: int = 1, per_page: int = 10) -> Dict[str, Any]:
    """
    Paginate a list of items
    Returns dict with items, pagination info
    """
    total = len(items)
    start = (page - 1) * per_page
    end = start + per_page
    
    return {
        "items": items[start:end],
        "page": page,
        "per_page": per_page,
        "total": total,
        "pages": (total + per_page - 1) // per_page
    }


def format_datetime(dt: datetime, format_str: str = "%Y-%m-%d %H:%M:%S") -> str:
    """Format datetime as string"""
    return dt.strftime(format_str)


def parse_datetime(date_str: str, format_str: str = "%Y-%m-%d %H:%M:%S") -> Optional[datetime]:
    """Parse datetime from string"""
    try:
        return datetime.strptime(date_str, format_str)
    except ValueError:
        return None


def generate_slug(text: str) -> str:
    """Generate URL-friendly slug from text"""
    import re
    
    # Convert to lowercase
    text = text.lower()
    
    # Replace spaces with hyphens
    text = re.sub(r'\s+', '-', text)
    
    # Remove non-alphanumeric characters except hyphens
    text = re.sub(r'[^a-z0-9-]', '', text)
    
    # Remove multiple consecutive hyphens
    text = re.sub(r'-+', '-', text)
    
    # Remove leading/trailing hyphens
    text = text.strip('-')
    
    return text


def calculate_completion_rate(completed: int, total: int) -> float:
    """Calculate completion rate percentage"""
    return calculate_percentage(completed, total)


def get_time_ago(dt: datetime) -> str:
    """Get human-readable time ago string"""
    now = datetime.utcnow()
    diff = now - dt
    
    seconds = diff.total_seconds()
    
    if seconds < 60:
        return "just now"
    elif seconds < 3600:
        minutes = int(seconds / 60)
        return f"{minutes} minute{'s' if minutes != 1 else ''} ago"
    elif seconds < 86400:
        hours = int(seconds / 3600)
        return f"{hours} hour{'s' if hours != 1 else ''} ago"
    elif seconds < 604800:
        days = int(seconds / 86400)
        return f"{days} day{'s' if days != 1 else ''} ago"
    else:
        weeks = int(seconds / 604800)
        return f"{weeks} week{'s' if weeks != 1 else ''} ago"


def clamp(value: float, min_value: float, max_value: float) -> float:
    """Clamp value between min and max"""
    return max(min_value, min(max_value, value))
