# config.py (updated - adding Google OAuth and Email config)
import os
from dotenv import load_dotenv
from urllib.parse import urlparse

# Load environment variables from .env file
load_dotenv()

class Config:
    """Base configuration."""
    # Flask
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    FLASK_ENV = os.environ.get('FLASK_ENV', 'development')
    DEBUG = os.environ.get('FLASK_DEBUG', 'True').lower() in ('true', '1', 't')
    
    # Database - PostgreSQL only
    DATABASE_URL = os.environ.get('DATABASE_URL')
    
    if DATABASE_URL:
        # Parse and ensure postgresql:// scheme (not postgres://)
        parsed_url = urlparse(DATABASE_URL)
        if parsed_url.scheme == 'postgres':
            DATABASE_URL = DATABASE_URL.replace('postgres://', 'postgresql://', 1)
        
        SQLALCHEMY_DATABASE_URI = DATABASE_URL
    else:
        # Fallback to SQLite only if absolutely necessary
        SQLALCHEMY_DATABASE_URI = 'sqlite:///app.db'
    
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_pre_ping': True,
        'pool_recycle': 300,
        'pool_size': 10,
        'max_overflow': 20,
    }
    
    # Google OAuth Configuration
    GOOGLE_CLIENT_ID = os.environ.get('GOOGLE_CLIENT_ID')
    GOOGLE_CLIENT_SECRET = os.environ.get('GOOGLE_CLIENT_SECRET')
    GOOGLE_DISCOVERY_URL = os.environ.get('GOOGLE_DISCOVERY_URL', 'https://accounts.google.com/.well-known/openid-configuration')
    
    # Email Configuration for Verification Codes
    EMAIL_HOST = os.environ.get('EMAIL_HOST', 'smtp.gmail.com')
    EMAIL_PORT = int(os.environ.get('EMAIL_PORT', 587))
    EMAIL_USER = os.environ.get('EMAIL_USER')
    EMAIL_PASSWORD = os.environ.get('EMAIL_PASSWORD')
    EMAIL_FROM = os.environ.get('EMAIL_FROM', EMAIL_USER)
    
    # Malum Payment Gateway
    MALUM_BUSINESS_ID = os.environ.get('MALUM_BUSINESS_ID')
    MALUM_SECRET_KEY = os.environ.get('MALUM_SECRET_KEY')
    MALUM_WEBHOOK_KEY = os.environ.get('MALUM_WEBHOOK_KEY')
    
    # Use the full URLs from environment, fallback to localhost
    MALUM_SUCCESS_URL = os.environ.get('MALUM_SUCCESS_URL', 'http://localhost:5000/payment/success')
    MALUM_CANCEL_URL = os.environ.get('MALUM_CANCEL_URL', 'http://localhost:5000/payment/cancel')
    MALUM_WEBHOOK_URL = os.environ.get('MALUM_WEBHOOK_URL', 'http://localhost:5000/webhooks/malum')
    
    # Security
    SESSION_COOKIE_SECURE = os.environ.get('SESSION_COOKIE_SECURE', 'False').lower() in ('true', '1', 't')
    SESSION_COOKIE_HTTPONLY = os.environ.get('SESSION_COOKIE_HTTPONLY', 'True').lower() in ('true', '1', 't')
    SESSION_COOKIE_SAMESITE = os.environ.get('SESSION_COOKIE_SAMESITE', 'Lax')
    
    # Rate Limiting
    LOGIN_RATE_LIMIT = f"{os.environ.get('LOGIN_RATE_LIMIT', '5')} per minute"
    REGISTER_RATE_LIMIT = f"{os.environ.get('REGISTER_RATE_LIMIT', '10')} per minute"
    WEBHOOK_RATE_LIMIT = f"{os.environ.get('WEBHOOK_RATE_LIMIT', '30')} per minute"
    GLOBAL_RATE_LIMIT = f"{os.environ.get('GLOBAL_RATE_LIMIT', '200')} per day"
    
    # Application Settings
    ADMIN_EMAIL = os.environ.get('ADMIN_EMAIL', 'admin@example.com')
    SITE_NAME = os.environ.get('SITE_NAME', 'Roblox Limiteds Shop')
    CURRENCY = os.environ.get('CURRENCY', 'USD')
    APP_BASE_URL = os.environ.get('APP_BASE_URL', 'http://localhost:5000')


class DevelopmentConfig(Config):
    """Development configuration."""
    DEBUG = True
    SQLALCHEMY_ECHO = True  # Log SQL queries


class TestingConfig(Config):
    """Testing configuration."""
    TESTING = True
    # Use test database
    DATABASE_URL = os.environ.get('TEST_DATABASE_URL', 'postgresql://localhost:5432/roblox_shop_test')
    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    WTF_CSRF_ENABLED = False


class ProductionConfig(Config):
    """Production configuration."""
    DEBUG = False
    SESSION_COOKIE_SECURE = True
    PREFERRED_URL_SCHEME = 'https'
    
    # Stronger rate limiting in production
    LOGIN_RATE_LIMIT = '3 per minute'
    REGISTER_RATE_LIMIT = '5 per minute'
    
    # Production database (should be set in environment)
    DATABASE_URL = os.environ.get('DATABASE_URL')
    SQLALCHEMY_DATABASE_URI = DATABASE_URL


# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}