# Author: Prof. MM Ghassemi <ghassem3@msu.edu>

# --------------------------------------------------
# Import Requirements
# --------------------------------------------------
import os
from flask import Flask
from flask_failsafe import failsafe


# --------------------------------------------------
# Create a Failsafe Web Application
# --------------------------------------------------
@failsafe
def create_app():
    app = Flask(__name__)

    # ✅ Correct import path for your folder structure:
    # flask_app/database/database.py → .database.database
    from .database.database import Database

    # Initialize and build database tables if needed
    db = Database()
    db.createTables(purge=True)

    # Register routes only after DB setup
    with app.app_context():
        from . import routes
        return app


