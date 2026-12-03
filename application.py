"""
application.py
Application factory de Flask para RepartoOpt.
"""

from flask import Flask
from config import SECRET_KEY


def create_app() -> Flask:
    app = Flask(__name__, static_folder="static", template_folder="templates")
    app.config["SECRET_KEY"] = SECRET_KEY

    from app import bp as main_bp
    app.register_blueprint(main_bp)

    return app
