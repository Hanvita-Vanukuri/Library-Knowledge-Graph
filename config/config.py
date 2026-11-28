"""Application configuration.

All secrets (Neo4j URI, username and password) are read from the ".env" file
in the project root. Nothing sensitive is hardcoded in the source code.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Reads BASE_DIR/.env into environment variables (does nothing if it is missing).
load_dotenv(BASE_DIR / ".env")


class Config:
    # --- Neo4j connection (from .env) ---
    NEO4J_URI = (os.getenv("NEO4J_URI") or "").strip()
    NEO4J_USERNAME = (os.getenv("NEO4J_USERNAME") or "").strip()
    NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD") or ""
    NEO4J_DATABASE = (os.getenv("NEO4J_DATABASE") or "").strip() or None

    # --- Folders ---
    UPLOAD_FOLDER = BASE_DIR / "uploads"
    DATA_FOLDER = BASE_DIR / "data"

    # --- Upload rules ---
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB
    ALLOWED_EXTENSIONS = {".csv"}

    # --- Limits for result lists ---
    MAX_RESULTS = 1000
    GRAPH_DEFAULT_LIMIT = 40
    GRAPH_MAX_LIMIT = 200

    # --- Web server ---
    HOST = os.getenv("FLASK_HOST", "127.0.0.1")
    PORT = int(os.getenv("FLASK_PORT", "5000"))
    DEBUG = os.getenv("FLASK_DEBUG", "false").lower() == "true"
