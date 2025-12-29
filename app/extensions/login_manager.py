# app/extensions/login_manager.py
from flask_login import LoginManager
from app.extensions.database import User

# Create LoginManager instance
login_manager = LoginManager()

# Configure login settings
login_manager.login_view = 'auth.login'
login_manager.login_message = 'Please log in to access this page.'
login_manager.login_message_category = 'warning'
login_manager.session_protection = 'strong'

@login_manager.user_loader
def load_user(user_id):
    """
    Flask-Login callback to reload user object from user ID stored in session.
    """
    try:
        return User.query.get(int(user_id))
    except (ValueError, TypeError):
        return None
    except Exception as e:
        from flask import current_app
        current_app.logger.error(f"Error loading user {user_id}: {e}")
        return None