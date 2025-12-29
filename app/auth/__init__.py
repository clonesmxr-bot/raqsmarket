# app/auth/__init__.py
from flask import Blueprint

auth_bp = Blueprint(
    'auth',
    __name__,
    url_prefix='/auth',
    template_folder='../templates/auth',  # point to your existing templates
    static_folder='../static'
)

from . import routes  # noqa: E402, F401
