"""
Rate Limiting Middleware
Prevents API abuse by limiting requests per user/IP
"""

import time
from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from typing import Callable, Dict
from collections import defaultdict
from datetime import datetime, timedelta


class RateLimiter:
    """
    Simple in-memory rate limiter
    For production, use Redis or similar
    """
    
    def __init__(self, max_requests: int = 100, window_seconds: int = 60):
        """
        Initialize rate limiter
        
        Args:
            max_requests: Maximum requests allowed in the time window
            window_seconds: Time window in seconds
        """
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests: Dict[str, list] = defaultdict(list)
    
    def is_allowed(self, key: str) -> bool:
        """
        Check if request is allowed
        
        Args:
            key: Identifier (IP address or user ID)
            
        Returns:
            True if allowed, False if rate limit exceeded
        """
        now = time.time()
        cutoff = now - self.window_seconds
        
        # Remove old requests
        self.requests[key] = [
            req_time for req_time in self.requests[key]
            if req_time > cutoff
        ]
        
        # Check if under limit
        if len(self.requests[key]) < self.max_requests:
            self.requests[key].append(now)
            return True
        
        return False
    
    def get_remaining(self, key: str) -> int:
        """Get remaining requests for key"""
        now = time.time()
        cutoff = now - self.window_seconds
        
        # Remove old requests
        self.requests[key] = [
            req_time for req_time in self.requests[key]
            if req_time > cutoff
        ]
        
        return max(0, self.max_requests - len(self.requests[key]))
    
    def get_reset_time(self, key: str) -> int:
        """Get time until rate limit resets (seconds)"""
        if not self.requests[key]:
            return 0
        
        oldest_request = min(self.requests[key])
        reset_time = oldest_request + self.window_seconds
        
        return max(0, int(reset_time - time.time()))


# Global rate limiters for different tiers
rate_limiters = {
    "default": RateLimiter(max_requests=100, window_seconds=60),  # 100 req/min
    "auth": RateLimiter(max_requests=10, window_seconds=300),      # 10 req/5min for auth
    "file_upload": RateLimiter(max_requests=20, window_seconds=60), # 20 uploads/min
}


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Middleware to enforce rate limiting
    """
    
    async def dispatch(self, request: Request, call_next: Callable):
        """
        Check rate limit before processing request
        
        Args:
            request: The incoming request
            call_next: The next middleware/endpoint in the chain
            
        Returns:
            Response object or 429 Too Many Requests
        """
        # Get client identifier (IP or user ID)
        client_ip = request.client.host if request.client else "unknown"
        
        # Select appropriate rate limiter based on path
        path = request.url.path
        
        if "/auth/" in path or "/login" in path or "/register" in path:
            limiter = rate_limiters["auth"]
            limiter_type = "auth"
        elif "/upload" in path or "/files" in path:
            limiter = rate_limiters["file_upload"]
            limiter_type = "file_upload"
        else:
            limiter = rate_limiters["default"]
            limiter_type = "default"
        
        # Check rate limit
        if not limiter.is_allowed(client_ip):
            remaining = limiter.get_remaining(client_ip)
            reset_time = limiter.get_reset_time(client_ip)
            
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={
                    "error": "Rate limit exceeded",
                    "message": f"Too many requests. Please try again in {reset_time} seconds.",
                    "limit_type": limiter_type,
                    "retry_after": reset_time
                },
                headers={
                    "X-RateLimit-Limit": str(limiter.max_requests),
                    "X-RateLimit-Remaining": str(remaining),
                    "X-RateLimit-Reset": str(reset_time),
                    "Retry-After": str(reset_time)
                }
            )
        
        # Add rate limit headers to response
        response = await call_next(request)
        
        remaining = limiter.get_remaining(client_ip)
        reset_time = limiter.get_reset_time(client_ip)
        
        response.headers["X-RateLimit-Limit"] = str(limiter.max_requests)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(reset_time)
        
        return response
