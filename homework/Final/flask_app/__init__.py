# flask_app/__init__.py

import os
from flask import Flask
from flask_socketio import SocketIO
from .db import init_db

# Create SocketIO object at module level
socketio = SocketIO(cors_allowed_origins="*")


def create_app():
    """Application factory for the When2Meet+ final app."""
    app = Flask(__name__)

    # Secret key for sessions (override with SECRET_KEY env var in deployment)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-change-me")

    # Initialize database and tables
    init_db()

    # Import and register blueprint AFTER app creation to avoid circular imports
    from .routes import main_bp
    app.register_blueprint(main_bp)

    # Attach SocketIO to this app
    socketio.init_app(app)

    return app
