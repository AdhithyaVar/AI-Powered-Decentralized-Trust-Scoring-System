"""
Error Tracking Middleware
Captures and logs errors for monitoring and debugging
"""

import traceback
import logging
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from typing import Callable
from datetime import datetime

# Configure logger
logging.basicConfig(level=logging.ERROR)
error_logger = logging.getLogger("error_tracker")


class ErrorTrackingMiddleware(BaseHTTPMiddleware):
    """
    Middleware to catch and log all errors
    """
    
    async def dispatch(self, request: Request, call_next: Callable):
        """
        Catch errors and log them
        
        Args:
            request: The incoming request
            call_next: The next middleware/endpoint in the chain
            
        Returns:
            Response object or error response
        """
        try:
            response = await call_next(request)
            return response
            
        except Exception as e:
            # Log the error with full traceback
            error_details = {
                "timestamp": datetime.utcnow().isoformat(),
                "method": request.method,
                "url": str(request.url),
                "path": request.url.path,
                "client_ip": request.client.host if request.client else None,
                "error_type": type(e).__name__,
                "error_message": str(e),
                "traceback": traceback.format_exc()
            }
            
            error_logger.error(f"Error occurred: {error_details}")
            
            # Return user-friendly error response
            return JSONResponse(
                status_code=500,
                content={
                    "error": "Internal Server Error",
                    "message": "An unexpected error occurred. Please try again later.",
                    "timestamp": error_details["timestamp"],
                    "path": error_details["path"]
                }
            )
