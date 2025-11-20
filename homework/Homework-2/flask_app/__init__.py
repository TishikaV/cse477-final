cat > flask_app/__init__.py << 'EOF'
# Author: Prof. MM Ghassemi <ghassem3@msu.edu>

# --------------------------------------------------
# Import Requirements
# --------------------------------------------------
from flask import Flask
from flask_failsafe import failsafe

# --------------------------------------------------
# Create a Failsafe Web Application
# --------------------------------------------------
@failsafe
def create_app():
    app = Flask(__name__)

    # Import and initialize the database
    from .utils.database.database import Database
    db = Database()
    db.createTables(purge=True)

    # Register routes
    with app.app_context():
        from . import routes
        return app
EOF
