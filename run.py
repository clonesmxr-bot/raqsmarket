# run.py (updated for auth only)
import os
import logging
from flask import Flask, redirect, url_for, session, request
from functools import wraps
from app import create_app
from config import config

# ========== LOGGING CONFIGURATION ==========
# Configure logging to only show errors and filter out debug messages
logging.basicConfig(
    level=logging.WARNING,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('app.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# ========== ENVIRONMENT SETUP ==========
env = os.environ.get('FLASK_ENV', 'development')

# FIX: Pass the string key, not the class object
config_name = env if env in config else 'default'
app = create_app(config_name)  # Pass the string, not the class

# ========== SECURITY DECORATORS ==========
def login_required(view):
    @wraps(view)
    def wrapped_view(**kwargs):
        if 'user_id' not in session:
            return redirect(url_for('auth.login', next=request.url))
        return view(**kwargs)
    return wrapped_view

def admin_required(view):
    @wraps(view)
    def wrapped_view(**kwargs):
        from app.extensions.database import db, User  # FIXED IMPORT
        
        if 'user_id' not in session:
            return redirect(url_for('auth.login', next=request.url))
        
        user = User.query.get(session['user_id'])
        if not user or not user.is_admin:
            from flask import abort
            abort(403)
        
        return view(**kwargs)
    return wrapped_view

# ========== REDIRECT ROUTES ==========
@app.route('/')
def home_redirect():
    """
    Homepage redirect - goes to login
    """
    return redirect(url_for('auth.login'))

@app.route('/dashboard')
@login_required
def user_dashboard():
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Dashboard</title>
        <style>
            body { font-family: sans-serif; padding: 2rem; background: #f5f5f5; }
            .container { max-width: 600px; margin: 0 auto; background: white; padding: 2rem; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Welcome!</h1>
            <p>You are logged in. Dashboard coming soon.</p>
            <p><a href="/auth/logout">Logout</a></p>
        </div>
    </body>
    </html>
    '''

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth.login'))

# ========== ERROR HANDLERS ==========
@app.errorhandler(404)
def not_found_error(error):
    return '''
    <!DOCTYPE html>
    <html>
    <head><title>404 - Page Not Found</title></head>
    <body>
        <h1>404 - Page Not Found</h1>
        <p>The requested page does not exist.</p>
        <a href="/">Return Home</a>
    </body>
    </html>
    ''', 404

@app.errorhandler(403)
def forbidden_error(error):
    return '''
    <!DOCTYPE html>
    <html>
    <head><title>403 - Forbidden</title></head>
    <body>
        <h1>403 - Access Denied</h1>
        <p>You do not have permission to access this resource.</p>
        <a href="/">Return Home</a>
    </body>
    </html>
    ''', 403

@app.errorhandler(500)
def internal_error(error):
    logger.error(f"Server Error: {error}")
    return '''
    <!DOCTYPE html>
    <html>
    <head><title>500 - Server Error</title></head>
    <body>
        <h1>500 - Internal Server Error</h1>
        <p>An unexpected error occurred. Please try again later.</p>
        <a href="/">Return Home</a>
    </body>
    </html>
    ''', 500
# ========== APPLICATION START ==========
if __name__ == '__main__':
    if env == 'production':
        logger.info("Starting application in PRODUCTION mode")
        
        app.config.update(
            DEBUG=False,
            SESSION_COOKIE_SECURE=True,
            SESSION_COOKIE_HTTPONLY=True,
            SESSION_COOKIE_SAMESITE='Lax',
            PREFERRED_URL_SCHEME='https'
        )
        
        app.run(
            host='0.0.0.0',
            port=int(os.environ.get('PORT', 5000)),
            debug=False
        )
    else:
        logger.info("Starting application in DEVELOPMENT mode")
        
        app.config.update(
            DEBUG=True,
            SESSION_COOKIE_SECURE=False
        )
        
        app.run(
            debug=True,
            host='0.0.0.0',
            port=5000,
            use_reloader=True
        )