# app/auth/utils.py
import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

def send_email(to_email, subject, body_html, body_text=None, app=None):
    """Send email using Gmail SMTP"""
    # Import here to avoid circular imports
    from flask import current_app
    
    # Get app context
    if app is None:
        app = current_app
    
    # Get email configuration from app config or environment variables
    smtp_server = app.config.get('EMAIL_HOST', 'smtp.gmail.com')
    smtp_port = app.config.get('EMAIL_PORT', 587)
    smtp_user = app.config.get('EMAIL_USER')
    smtp_password = app.config.get('EMAIL_PASSWORD')
    email_from = app.config.get('EMAIL_FROM', smtp_user)
    
    if not smtp_user or not smtp_password:
        print(f"Email not configured. Would send to {to_email}: {subject}")
        return
    
    # Create message
    msg = MIMEMultipart('alternative')
    msg['Subject'] = subject
    msg['From'] = email_from
    msg['To'] = to_email
    
    # Attach both HTML and plain text versions
    if body_text:
        part1 = MIMEText(body_text, 'plain')
        msg.attach(part1)
    
    part2 = MIMEText(body_html, 'html')
    msg.attach(part2)
    
    # Send email
    try:
        context = ssl.create_default_context()
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.starttls(context=context)
            server.login(smtp_user, smtp_password)
            server.send_message(msg)
        print(f"Email sent to {to_email}")
    except Exception as e:
        print(f"Failed to send email: {e}")

def send_verification_email(to_email, code, app=None):
    subject = "Verify Your Email - Roblox Limiteds Shop"
    body_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
            .header {{ background: linear-gradient(135deg, #EAB308, #6366F1); color: white; padding: 20px; text-align: center; }}
            .code {{ font-size: 32px; font-weight: bold; letter-spacing: 10px; text-align: center; margin: 30px 0; color: #EAB308; }}
            .footer {{ margin-top: 30px; padding-top: 20px; border-top: 1px solid #eee; font-size: 12px; color: #666; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>Roblox Limiteds Shop</h1>
            </div>
            <h2>Verify Your Email</h2>
            <p>Thank you for registering! Please use the verification code below to complete your registration:</p>
            <div class="code">{code}</div>
            <p>This code will expire in 10 minutes.</p>
            <p>If you didn't request this verification, please ignore this email.</p>
            <div class="footer">
                <p>© 2024 Roblox Limiteds Shop. All rights reserved.</p>
            </div>
        </div>
    </body>
    </html>
    """
    
    body_text = f"""
    Verify Your Email - Roblox Limiteds Shop
    
    Thank you for registering! Please use the verification code below to complete your registration:
    
    Verification Code: {code}
    
    This code will expire in 10 minutes.
    
    If you didn't request this verification, please ignore this email.
    
    © 2024 Roblox Limiteds Shop. All rights reserved.
    """
    
    send_email(to_email, subject, body_html, body_text, app)

def send_password_reset_email(to_email, reset_token, app=None):
    # Get app context for URL
    from flask import current_app
    if app is None:
        app = current_app
    
    reset_url = f"{app.config.get('APP_BASE_URL', 'http://localhost:5000')}/auth/reset-password/{reset_token}"
    
    subject = "Reset Your Password - Roblox Limiteds Shop"
    body_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
            .header {{ background: linear-gradient(135deg, #EAB308, #6366F1); color: white; padding: 20px; text-align: center; }}
            .button {{ display: inline-block; padding: 12px 24px; background: linear-gradient(135deg, #EAB308, #CA8A04); color: white; text-decoration: none; border-radius: 5px; font-weight: bold; }}
            .footer {{ margin-top: 30px; padding-top: 20px; border-top: 1px solid #eee; font-size: 12px; color: #666; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>Roblox Limiteds Shop</h1>
            </div>
            <h2>Reset Your Password</h2>
            <p>We received a request to reset your password. Click the button below to create a new password:</p>
            <p style="text-align: center;">
                <a href="{reset_url}" class="button">Reset Password</a>
            </p>
            <p>If the button doesn't work, copy and paste this link into your browser:</p>
            <p style="word-break: break-all; color: #666;">{reset_url}</p>
            <p>This link will expire in 1 hour.</p>
            <p>If you didn't request a password reset, please ignore this email.</p>
            <div class="footer">
                <p>© 2024 Roblox Limiteds Shop. All rights reserved.</p>
            </div>
        </div>
    </body>
    </html>
    """
    
    body_text = f"""
    Reset Your Password - Roblox Limiteds Shop
    
    We received a request to reset your password. Use the link below to create a new password:
    
    {reset_url}
    
    This link will expire in 1 hour.
    
    If you didn't request a password reset, please ignore this email.
    
    © 2024 Roblox Limiteds Shop. All rights reserved.
    """
    
    send_email(to_email, subject, body_html, body_text, app)

def send_two_factor_email(to_email, code, app=None):
    subject = "Two-Factor Authentication Code - Roblox Limiteds Shop"
    body_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
            .header {{ background: linear-gradient(135deg, #EAB308, #6366F1); color: white; padding: 20px; text-align: center; }}
            .code {{ font-size: 32px; font-weight: bold; letter-spacing: 10px; text-align: center; margin: 30px 0; color: #EAB308; }}
            .warning {{ background-color: #FEE2E2; border-left: 4px solid #EF4444; padding: 10px; margin: 20px 0; }}
            .footer {{ margin-top: 30px; padding-top: 20px; border-top: 1px solid #eee; font-size: 12px; color: #666; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>Roblox Limiteds Shop</h1>
            </div>
            <h2>Two-Factor Authentication</h2>
            <p>We detected a login attempt from a new device or location. Please use the verification code below to complete your login:</p>
            <div class="code">{code}</div>
            <p>This code will expire in 5 minutes.</p>
            <div class="warning">
                <strong>Security Alert:</strong> If you did not attempt to log in, please change your password immediately and contact support.
            </div>
            <div class="footer">
                <p>© 2024 Roblox Limiteds Shop. All rights reserved.</p>
            </div>
        </div>
    </body>
    </html>
    """
    
    body_text = f"""
    Two-Factor Authentication - Roblox Limiteds Shop
    
    We detected a login attempt from a new device or location. Please use the verification code below to complete your login:
    
    Verification Code: {code}
    
    This code will expire in 5 minutes.
    
    SECURITY ALERT: If you did not attempt to log in, please change your password immediately and contact support.
    
    © 2024 Roblox Limiteds Shop. All rights reserved.
    """
    
    send_email(to_email, subject, body_html, body_text, app)