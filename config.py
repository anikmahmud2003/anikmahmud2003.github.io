import os
from dotenv import load_dotenv

load_dotenv()

SITE_URL = os.getenv("SITE_URL", "http://localhost:5000")
JWT_SECRET = os.getenv("JWT_SECRET", "anik-mahmud-secret-key-for-jwt-tokens-2024-very-long-extra-secure")
COOKIE_NAME = "admin_token"
