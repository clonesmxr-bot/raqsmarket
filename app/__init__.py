# app/__init__.py
from flask import Flask
from config import config


def create_app(config_name='default'):
    app = Flask(__name__)
    app.config.from_object(config[config_name])

    from app.extensions.database import db, migrate
    from app.extensions.login_manager import login_manager
    from app.extensions.csrf import csrf
    from app.extensions.rate_limiter import limiter

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    # Register blueprints
    from app.auth import auth_bp
    app.register_blueprint(auth_bp)

    return app
