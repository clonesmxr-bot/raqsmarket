# app/extensions/csrf.py
from flask_wtf.csrf import CSRFProtect, CSRFError, generate_csrf
from flask import current_app, request, jsonify
import logging

# Create CSRFProtect instance
csrf = CSRFProtect()

# Security logger
logger = logging.getLogger('csrf_security')

def init_csrf(app):
    """
    Initialize CSRF protection.
    """
    csrf.init_app(app)
    
    # Configure CSRF settings
    app.config.update({
        'WTF_CSRF_ENABLED': True,
        'WTF_CSRF_SECRET_KEY': app.config.get('SECRET_KEY'),
        'WTF_CSRF_TIME_LIMIT': 3600,
        'WTF_CSRF_SSL_STRICT': True if app.config.get('SESSION_COOKIE_SECURE') else False,
        'WTF_CSRF_COOKIE_NAME': '_csrf_token',
        'WTF_CSRF_COOKIE_SECURE': app.config.get('SESSION_COOKIE_SECURE', False),
        'WTF_CSRF_COOKIE_HTTPONLY': True,
        'WTF_CSRF_COOKIE_SAMESITE': 'Strict',
        'WTF_CSRF_FIELD_NAME': 'csrf_token',
    })
    
    # CSRF error handler
    @app.errorhandler(CSRFError)
    def handle_csrf_error(e):
        client_ip = request.remote_addr
        path = request.path
        
        logger.warning(f"CSRF blocked - IP: {client_ip}, Path: {path}")
        
        if request.is_json or request.path.startswith('/api/'):
            return jsonify({'error': 'csrf_failed', 'message': 'Security token invalid'}), 400
        else:
            return 'Security token invalid. Please refresh and try again.', 400
    
    # Security headers
    @app.after_request
    def add_security_headers(response):
        """Add security headers to all responses."""
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-XSS-Protection'] = '1; mode=block'
        return response
    
    logger.info("CSRF Protection initialized")
    return csrf