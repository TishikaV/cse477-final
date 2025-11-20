# Author: Prof. MM Ghassemi <ghassem3@msu.edu>

#--------------------------------------------------
# Import Requirements
#--------------------------------------------------
import os
from flask import Flask
from flask_socketio import SocketIO
from flask_failsafe import failsafe

# Use threading to avoid eventlet/gevent issues
socketio = SocketIO(async_mode="threading")

#--------------------------------------------------
# Create a Failsafe Web Application
#--------------------------------------------------
@failsafe
def create_app(debug=False):
    app = Flask(__name__)

    # NEW IN HOMEWORK 3 ----------------------------
    # This will prevent issues with cached static files
    app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0
    app.debug = debug
    # The secret key is used to cryptographically-sign the cookies used for storing the session data.
    app.secret_key = "AKWNF1231082fksejfOSEHFOISEHF24142124124124124iesfhsoijsopdjf"
    # ----------------------------------------------

    # Database + table creation
    try:
        from .utils.database.database import database

        db = database()
        # In local Docker, this will create all tables + seed data.
        # In Cloud Run, if the DB is not reachable, this will raise
        # and we catch it so that the app can still start.
        db.createTables(purge=True)

        # Default users for HW3
        db.createUser(email="owner@email.com", password="password", role="owner")
        db.createUser(email="guest@email.com", password="password", role="guest")

        print("✅ Database tables created and default users added.")
    except Exception as e:
        # Don't crash the whole service if DB is not reachable
        print("⚠️ WARNING: Failed to initialize database in create_app:", e)

    socketio.init_app(app)

    with app.app_context():
        from . import routes
        return app
