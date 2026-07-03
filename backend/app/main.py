"""
Main FastAPI Application
Entry point for the Trust Scoring System backend
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse
from contextlib import asynccontextmanager
import uvicorn

from .config import settings
from .database import init_db

# Import routers
from .api import auth, users, projects, trust_scores, disputes, contracts, notifications, files, ml, websocket
from .api.formula_score import router as formula_router  # Gap 2

# Import middleware
from .middleware import (
    RequestLoggingMiddleware,
    RateLimitMiddleware,
    ErrorTrackingMiddleware,
    SecurityHeadersMiddleware
)

# Import background tasks
from .tasks import start_background_tasks, stop_background_tasks


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan events - startup and shutdown
    """
    # Startup
    print("🚀 Starting Trust Scoring System...")
    init_db()
    print("✅ Database initialized")
    print(f"📊 ML Models path: {settings.MODELS_PATH}")
    print(f"🔗 Smart Contracts enabled")
    
    # Start background tasks
    start_background_tasks()
    print("⏰ Background tasks started")
    
    print(f"🌐 Server running at: http://localhost:8000")
    print(f"✅ API is operational")
    
    yield
    
    # Shutdown
    print("👋 Shutting down Trust Scoring System...")
    stop_background_tasks()
    print("✅ Background tasks stopped")


# Initialize FastAPI app with docs disabled
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-Powered Decentralized Trust Scoring System for Freelancers and Clients",
    docs_url=None,  # Disable Swagger UI
    redoc_url=None,  # Disable ReDoc
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.get_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add custom middleware (order matters - first added is outermost)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(ErrorTrackingMiddleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(RequestLoggingMiddleware)


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "✅ Trust Scoring System API - Running Successfully",
        "status": "operational",
        "version": settings.APP_VERSION,
        "features": {
            "ai_trust_scoring": True,
            "blockchain": True,
            "smart_contracts": True,
            "privacy_preserving": True
        }
    }


# Simple docs endpoint
@app.get("/docs")
async def docs():
    """API documentation status"""
    return {
        "message": "API Documentation",
        "status": "API is running successfully",
        "note": "Swagger UI is disabled for security in production mode",
        "health_check": "/health",
        "api_status": "operational"
    }


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT
    }


# Include API routers
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(users.router, prefix="/api/users", tags=["Users"])
app.include_router(projects.router, prefix="/api/projects", tags=["Projects"])
app.include_router(trust_scores.router, prefix="/api/trust-scores", tags=["Trust Scores"])
app.include_router(disputes.router, prefix="/api/disputes", tags=["Disputes"])
app.include_router(contracts.router, prefix="/api/contracts", tags=["Smart Contracts"])
app.include_router(notifications.router, prefix="/api", tags=["Notifications"])
app.include_router(files.router, prefix="/api", tags=["File Management"])
app.include_router(ml.router, prefix="/api", tags=["ML/AI"])
app.include_router(websocket.router, prefix="/api", tags=["WebSocket"])
app.include_router(formula_router, prefix="/api/trust-scores", tags=["Trust Scores"])  # Gap 2


# Global exception handler
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Handle HTTP exceptions"""
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Handle general exceptions"""
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG
    )
