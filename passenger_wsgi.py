import os
import sys

# Ensure the app directory is on the path
app_dir = os.path.dirname(os.path.abspath(__file__))
if app_dir not in sys.path:
    sys.path.insert(0, app_dir)

# Set environment to production
os.environ.setdefault("FLASK_ENV", "production")

# Import the Flask application
from app import app as application

# Alias for Passenger
app = application
