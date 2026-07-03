"""
API Tests
Test API endpoints
"""

import pytest
from fastapi import status


class TestRootEndpoints:
    """Test root and health endpoints"""
    
    def test_root_endpoint(self, client):
        """Test root endpoint"""
        response = client.get("/")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert "message" in data
        assert "version" in data
        assert data["status"] == "operational"
    
    def test_health_endpoint(self, client):
        """Test health check endpoint"""
        response = client.get("/health")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert data["status"] == "healthy"
        assert "version" in data


class TestAuthEndpoints:
    """Test authentication endpoints"""
    
    def test_register_user(self, client, sample_user_data):
        """Test user registration"""
        response = client.post("/api/auth/register", json=sample_user_data)
        
        # Should succeed or return 200/201
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_201_CREATED]
    
    def test_register_duplicate_user(self, client, sample_user_data):
        """Test duplicate user registration"""
        # Register once
        client.post("/api/auth/register", json=sample_user_data)
        
        # Try to register again
        response = client.post("/api/auth/register", json=sample_user_data)
        
        # Should fail with 400
        assert response.status_code == status.HTTP_400_BAD_REQUEST


class TestFileEndpoints:
    """Test file management endpoints"""
    
    def test_get_file_types(self, client):
        """Test getting file types"""
        response = client.get("/api/files/types")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        assert "file_types" in data
        assert len(data["file_types"]) > 0


class TestNotificationEndpoints:
    """Test notification endpoints"""
    
    def test_get_notifications_unauthorized(self, client):
        """Test getting notifications without auth"""
        response = client.get("/api/notifications")
        
        # Should require authentication
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


class TestRateLimiting:
    """Test rate limiting middleware"""
    
    def test_rate_limit_not_exceeded(self, client):
        """Test that rate limit is not exceeded with normal usage"""
        # Make 5 requests (well under limit)
        for _ in range(5):
            response = client.get("/health")
            assert response.status_code == status.HTTP_200_OK
            
            # Check rate limit headers
            assert "X-RateLimit-Limit" in response.headers
            assert "X-RateLimit-Remaining" in response.headers


class TestSecurityHeaders:
    """Test security headers middleware"""
    
    def test_security_headers_present(self, client):
        """Test that security headers are added"""
        response = client.get("/")
        
        # Check security headers
        assert "X-Content-Type-Options" in response.headers
        assert "X-Frame-Options" in response.headers
        assert "X-XSS-Protection" in response.headers
        assert "Strict-Transport-Security" in response.headers
        
        assert response.headers["X-Content-Type-Options"] == "nosniff"
        assert response.headers["X-Frame-Options"] == "DENY"
