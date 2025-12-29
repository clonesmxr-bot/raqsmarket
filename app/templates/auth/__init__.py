# app/auth/__init__.py
from flask import Blueprint, render_template, redirect, url_for, flash, request, session
from flask_login import login_user, logout_user, login_required, current_user
# app/auth/__init__.py
from flask import Blueprint

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

# Import routes
from . import routes

# We'll define routes separately to avoid circular imports
def init_auth_routes(app):
    """Initialize auth routes to avoid circular imports"""
    from app.extensions.database import db
    from app.models.user import User
    from datetime import datetime
    import requests
    from urllib.parse import urlencode
    
    # Import forms and utils here to avoid circular imports
    from .forms import LoginForm, RegisterForm, ForgotPasswordForm, ResetPasswordForm, VerifyEmailForm, TwoFactorForm
    from .utils import send_verification_email, send_password_reset_email, send_two_factor_email
    
    def get_google_provider_cfg():
        GOOGLE_DISCOVERY_URL = app.config.get('GOOGLE_DISCOVERY_URL', 'https://accounts.google.com/.well-known/openid-configuration')
        return requests.get(GOOGLE_DISCOVERY_URL).json()
    
    @auth_bp.route('/login', methods=['GET', 'POST'])
    def login():
        form = LoginForm()
        
        if form.validate_on_submit():
            user = User.query.filter_by(email=form.email.data).first()
            
            if user and user.password_hash and user.check_password(form.password.data):
                # Check if IP is suspicious
                client_ip = request.remote_addr
                
                # If IP changed, require 2FA
                if user.last_login_ip and user.last_login_ip != client_ip:
                    user.two_factor_required = True
                    two_factor_code = user.generate_two_factor_code()
                    db.session.commit()
                    
                    # Send 2FA code via email
                    send_two_factor_email(user.email, two_factor_code, app)
                    
                    session['pending_user_id'] = user.id
                    return redirect(url_for('auth.two_factor'))
                
                # Update login info
                user.last_login_ip = client_ip
                user.last_login_at = datetime.utcnow()
                db.session.commit()
                
                login_user(user, remember=form.remember.data)
                flash('Login successful!', 'success')
                
                # Simple redirect - you can change this later
                return redirect('/')
            else:
                flash('Invalid email or password', 'error')
        
        return render_template('auth/login.html', form=form)
    
    @auth_bp.route('/register', methods=['GET', 'POST'])
    def register():
        form = RegisterForm()
        
        if form.validate_on_submit():
            # Check if user already exists
            existing_user = User.query.filter_by(email=form.email.data).first()
            if existing_user and existing_user.password_hash:
                flash('Email already registered', 'error')
                return redirect(url_for('auth.register'))
            
            # Create new user
            user = User(
                email=form.email.data,
                username=form.username.data,
                email_verified=False
            )
            user.set_password(form.password.data)
            
            # Generate verification code
            verification_code = user.generate_verification_code()
            
            db.session.add(user)
            db.session.commit()
            
            # Send verification email
            send_verification_email(user.email, verification_code, app)
            
            session['pending_email'] = user.email
            flash('Registration successful! Please check your email for verification code.', 'success')
            return redirect(url_for('auth.verify_email'))
        
        return render_template('auth/register.html', form=form)
    
    @auth_bp.route('/verify-email', methods=['GET', 'POST'])
    def verify_email():
        form = VerifyEmailForm()
        
        if form.validate_on_submit():
            email = session.get('pending_email')
            if not email:
                flash('Session expired. Please register again.', 'error')
                return redirect(url_for('auth.register'))
            
            user = User.query.filter_by(email=email).first()
            
            if user and user.verification_code == form.code.data:
                # Check if code is expired
                if datetime.utcnow() > user.verification_code_expires:
                    flash('Verification code expired. Please request a new one.', 'error')
                    return redirect(url_for('auth.verify_email'))
                
                # Mark email as verified
                user.email_verified = True
                user.verification_code = None
                user.verification_code_expires = None
                db.session.commit()
                
                # Auto-login user
                login_user(user)
                flash('Email verified successfully!', 'success')
                return redirect('/')
            else:
                flash('Invalid verification code', 'error')
        
        return render_template('auth/verify_email.html', form=form)
    
    @auth_bp.route('/login/google')
    def login_google():
        google_provider_cfg = get_google_provider_cfg()
        authorization_endpoint = google_provider_cfg["authorization_endpoint"]
        
        # Prepare request for Google OAuth 2.0
        request_uri = authorization_endpoint + "?" + urlencode({
            "client_id": app.config.get('GOOGLE_CLIENT_ID'),
            "redirect_uri": url_for('auth.google_callback', _external=True),
            "response_type": "code",
            "scope": "openid email profile",
            "prompt": "select_account"
        })
        
        return redirect(request_uri)
    
    @auth_bp.route('/login/google/callback')
    def google_callback():
        code = request.args.get('code')
        
        # Get token endpoint
        google_provider_cfg = get_google_provider_cfg()
        token_endpoint = google_provider_cfg["token_endpoint"]
        
        # Prepare and send request to get tokens
        token_data = {
            "code": code,
            "client_id": app.config.get('GOOGLE_CLIENT_ID'),
            "client_secret": app.config.get('GOOGLE_CLIENT_SECRET'),
            "redirect_uri": url_for('auth.google_callback', _external=True),
            "grant_type": "authorization_code",
        }
        
        token_response = requests.post(
            token_endpoint,
            data=token_data,
            headers={'Content-Type': 'application/x-www-form-urlencoded'}
        )
        
        # Parse the tokens
        tokens = token_response.json()
        
        # Get userinfo from Google
        userinfo_endpoint = google_provider_cfg["userinfo_endpoint"]
        userinfo_response = requests.get(
            userinfo_endpoint,
            headers={"Authorization": f"Bearer {tokens['access_token']}"}
        )
        
        userinfo = userinfo_response.json()
        
        # Check if user exists by Google ID
        user = User.query.filter_by(google_id=userinfo["sub"]).first()
        
        if not user:
            # Check if user exists by email
            user = User.query.filter_by(email=userinfo["email"]).first()
            
            if user:
                # User exists but not with Google, update with Google ID
                user.google_id = userinfo["sub"]
                user.google_picture = userinfo.get("picture")
            else:
                # Create new user
                user = User(
                    email=userinfo["email"],
                    username=userinfo.get("name", ""),
                    google_id=userinfo["sub"],
                    google_picture=userinfo.get("picture"),
                    email_verified=userinfo.get("email_verified", False)
                )
                db.session.add(user)
        
        # Update last login
        user.last_login_ip = request.remote_addr
        user.last_login_at = datetime.utcnow()
        db.session.commit()
        
        # Log the user in
        login_user(user)
        
        return redirect('/')
    
    @auth_bp.route('/forgot-password', methods=['GET', 'POST'])
    def forgot_password():
        form = ForgotPasswordForm()
        
        if form.validate_on_submit():
            user = User.query.filter_by(email=form.email.data).first()
            
            if user and user.password_hash:  # Only for email/password users
                reset_token = user.generate_reset_token()
                db.session.commit()
                
                # Send password reset email
                send_password_reset_email(user.email, reset_token, app)
                
                flash('Password reset instructions have been sent to your email.', 'success')
                return redirect(url_for('auth.login'))
            else:
                flash('No account found with that email.', 'error')
        
        return render_template('auth/forgot_password.html', form=form)
    
    @auth_bp.route('/reset-password/<token>', methods=['GET', 'POST'])
    def reset_password(token):
        form = ResetPasswordForm()
        
        user = User.query.filter_by(reset_token=token).first()
        
        if not user or not user.reset_token_expires or datetime.utcnow() > user.reset_token_expires:
            flash('Invalid or expired reset token.', 'error')
            return redirect(url_for('auth.forgot_password'))
        
        if form.validate_on_submit():
            user.set_password(form.password.data)
            user.reset_token = None
            user.reset_token_expires = None
            db.session.commit()
            
            flash('Your password has been reset successfully!', 'success')
            return redirect(url_for('auth.login'))
        
        return render_template('auth/reset_password.html', form=form, token=token)
    
    @auth_bp.route('/two-factor', methods=['GET', 'POST'])
    def two_factor():
        form = TwoFactorForm()
        
        user_id = session.get('pending_user_id')
        if not user_id:
            return redirect(url_for('auth.login'))
        
        user = User.query.get(user_id)
        
        if form.validate_on_submit():
            if user.verify_two_factor_code(form.code.data):
                user.clear_two_factor_code()
                user.two_factor_required = False
                user.last_login_ip = request.remote_addr
                user.last_login_at = datetime.utcnow()
                db.session.commit()
                
                login_user(user)
                session.pop('pending_user_id', None)
                
                flash('Login successful!', 'success')
                return redirect('/')
            else:
                flash('Invalid verification code', 'error')
        
        return render_template('auth/two_factor.html', form=form)
    
    @auth_bp.route('/logout')
    @login_required
    def logout():
        logout_user()
        session.clear()
        flash('You have been logged out.', 'success')
        return redirect(url_for('auth.login'))