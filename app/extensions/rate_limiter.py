# app/extensions/rate_limiter.py
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask import request
import logging
import redis
import os

# Setup logger
logger = logging.getLogger('rate_limit_security')

# Try to connect to Redis
try:
    redis_client = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)
    redis_client.ping()
    storage_uri = "redis://localhost:6379/0"
    logger.info("Redis connected successfully")
except Exception as e:
    redis_client = None
    storage_uri = "memory://"
    logger.warning(f"Redis not available, using memory: {e}")

# Create rate limiter
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"],
    storage_uri=storage_uri,
    strategy="fixed-window",
    headers_enabled=True
)

def init_rate_limiter(app):
    """
    Initialize rate limiter.
    """
    limiter.init_app(app)
    
    # Store in app config
    app.config.update({
        'RATELIMIT_ENABLED': True,
        'RATELIMIT_STORAGE_URL': storage_uri,
        'RATELIMIT_REDIS_AVAILABLE': redis_client is not None
    })
    
    logger.info(f"Rate limiter initialized (Redis: {redis_client is not None})")
    return limiter

# Helper decorators
def login_limit(f):
    """Rate limit for login attempts."""
    return limiter.limit("5 per minute")(f)

def checkout_limit(f):
    """Rate limit for checkout."""
    return limiter.limit("3 per minute")(f)

def webhook_limit(f):
    """Rate limit for webhooks."""
    return limiter.limit("30 per minute")(f)