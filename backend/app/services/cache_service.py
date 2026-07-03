"""
Advanced Caching Service
Redis-based caching for performance optimization
"""

import redis
import json
import pickle
from typing import Any, Optional, Union
from datetime import timedelta
import os


class CacheService:
    """Advanced caching with Redis"""
    
    def __init__(self):
        # Connect to Redis
        redis_host = os.getenv('REDIS_HOST', 'localhost')
        redis_port = int(os.getenv('REDIS_PORT', '6379'))
        redis_db = int(os.getenv('REDIS_DB', '0'))
        redis_password = os.getenv('REDIS_PASSWORD', None)
        
        try:
            self.redis_client = redis.Redis(
                host=redis_host,
                port=redis_port,
                db=redis_db,
                password=redis_password,
                decode_responses=False  # Handle binary data
            )
            # Test connection
            self.redis_client.ping()
            self.enabled = True
            print("✅ Redis cache connected")
        except Exception as e:
            print(f"⚠️ Redis not available: {e}")
            self.redis_client = None
            self.enabled = False
    
    def get(self, key: str, deserialize: bool = True) -> Optional[Any]:
        """
        Get value from cache
        
        Args:
            key: Cache key
            deserialize: Whether to deserialize the value
        
        Returns:
            Cached value or None if not found
        """
        if not self.enabled:
            return None
        
        try:
            value = self.redis_client.get(key)
            if value is None:
                return None
            
            if deserialize:
                try:
                    # Try JSON first
                    return json.loads(value)
                except:
                    # Fall back to pickle
                    return pickle.loads(value)
            
            return value
        except Exception as e:
            print(f"⚠️ Cache get error for {key}: {e}")
            return None
    
    def set(
        self,
        key: str,
        value: Any,
        ttl: int = 3600,
        serialize: bool = True
    ) -> bool:
        """
        Set value in cache
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds (default: 1 hour)
            serialize: Whether to serialize the value
        
        Returns:
            True if successful, False otherwise
        """
        if not self.enabled:
            return False
        
        try:
            if serialize:
                try:
                    # Try JSON first
                    serialized = json.dumps(value)
                except:
                    # Fall back to pickle for complex objects
                    serialized = pickle.dumps(value)
            else:
                serialized = value
            
            self.redis_client.setex(key, ttl, serialized)
            return True
        except Exception as e:
            print(f"⚠️ Cache set error for {key}: {e}")
            return False
    
    def delete(self, key: str) -> bool:
        """Delete key from cache"""
        if not self.enabled:
            return False
        
        try:
            self.redis_client.delete(key)
            return True
        except Exception as e:
            print(f"⚠️ Cache delete error for {key}: {e}")
            return False
    
    def exists(self, key: str) -> bool:
        """Check if key exists in cache"""
        if not self.enabled:
            return False
        
        try:
            return self.redis_client.exists(key) > 0
        except:
            return False
    
    def clear_pattern(self, pattern: str) -> int:
        """
        Clear all keys matching pattern
        
        Args:
            pattern: Pattern to match (e.g., "user:*")
        
        Returns:
            Number of keys deleted
        """
        if not self.enabled:
            return 0
        
        try:
            keys = self.redis_client.keys(pattern)
            if keys:
                return self.redis_client.delete(*keys)
            return 0
        except Exception as e:
            print(f"⚠️ Cache clear pattern error: {e}")
            return 0
    
    def increment(self, key: str, amount: int = 1) -> int:
        """Increment a counter"""
        if not self.enabled:
            return 0
        
        try:
            return self.redis_client.incrby(key, amount)
        except:
            return 0
    
    def decrement(self, key: str, amount: int = 1) -> int:
        """Decrement a counter"""
        if not self.enabled:
            return 0
        
        try:
            return self.redis_client.decrby(key, amount)
        except:
            return 0
    
    # Specialized caching methods
    
    def cache_user(self, user_id: int, user_data: dict, ttl: int = 1800):
        """Cache user data (30 min default)"""
        return self.set(f"user:{user_id}", user_data, ttl)
    
    def get_cached_user(self, user_id: int) -> Optional[dict]:
        """Get cached user data"""
        return self.get(f"user:{user_id}")
    
    def cache_trust_score(self, user_id: int, score_data: dict, ttl: int = 3600):
        """Cache trust score (1 hour default)"""
        return self.set(f"trust_score:{user_id}", score_data, ttl)
    
    def get_cached_trust_score(self, user_id: int) -> Optional[dict]:
        """Get cached trust score"""
        return self.get(f"trust_score:{user_id}")
    
    def cache_project(self, project_id: int, project_data: dict, ttl: int = 1800):
        """Cache project data (30 min default)"""
        return self.set(f"project:{project_id}", project_data, ttl)
    
    def get_cached_project(self, project_id: int) -> Optional[dict]:
        """Get cached project data"""
        return self.get(f"project:{project_id}")
    
    def cache_ml_prediction(self, key: str, prediction: Any, ttl: int = 7200):
        """Cache ML model predictions (2 hours default)"""
        return self.set(f"ml:prediction:{key}", prediction, ttl)
    
    def get_cached_ml_prediction(self, key: str) -> Optional[Any]:
        """Get cached ML prediction"""
        return self.get(f"ml:prediction:{key}")
    
    def invalidate_user_cache(self, user_id: int):
        """Invalidate all cache for a user"""
        self.delete(f"user:{user_id}")
        self.delete(f"trust_score:{user_id}")
        self.clear_pattern(f"user:{user_id}:*")
    
    def invalidate_project_cache(self, project_id: int):
        """Invalidate all cache for a project"""
        self.delete(f"project:{project_id}")
        self.clear_pattern(f"project:{project_id}:*")
    
    def get_stats(self) -> dict:
        """Get cache statistics"""
        if not self.enabled:
            return {'enabled': False}
        
        try:
            info = self.redis_client.info()
            return {
                'enabled': True,
                'keys': self.redis_client.dbsize(),
                'memory_used': info.get('used_memory_human', 'N/A'),
                'uptime_days': info.get('uptime_in_days', 0),
                'connected_clients': info.get('connected_clients', 0),
                'hit_rate': 'N/A'  # Would need custom tracking
            }
        except:
            return {'enabled': False}


# Cache decorator for functions
def cache_result(key_prefix: str, ttl: int = 3600):
    """
    Decorator to cache function results
    
    Usage:
        @cache_result('user_projects', ttl=1800)
        def get_user_projects(user_id):
            # expensive operation
            return projects
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            # Build cache key from function name and arguments
            cache_key = f"{key_prefix}:{func.__name__}:{str(args)}:{str(kwargs)}"
            
            # Try to get from cache
            cached = cache_service.get(cache_key)
            if cached is not None:
                return cached
            
            # Execute function and cache result
            result = func(*args, **kwargs)
            cache_service.set(cache_key, result, ttl)
            
            return result
        return wrapper
    return decorator


# Global cache service instance
cache_service = CacheService()
