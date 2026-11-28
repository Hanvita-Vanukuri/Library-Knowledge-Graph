"""Library Knowledge Graph - Flask application entry point.

Run with:  python app.py
"""

import logging

from flask import Flask, jsonify, render_template
from werkzeug.exceptions import HTTPException

from config import Config
from database import DatabaseError, db
from routes import register_routes

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("library_kg")


def create_app():
    app = Flask(__name__, static_folder="static", template_folder="templates")
    app.config["MAX_CONTENT_LENGTH"] = Config.MAX_CONTENT_LENGTH

    Config.UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
    Config.DATA_FOLDER.mkdir(parents=True, exist_ok=True)

    register_routes(app)

    @app.route("/")
    def index():
        return render_template("index.html")

    # ------------------------------------------------------------ error handlers
    @app.errorhandler(DatabaseError)
    def handle_database_error(error):
        return jsonify({"success": False, "message": error.message}), error.status_code

    @app.errorhandler(413)
    def handle_too_large(_error):
        limit_mb = Config.MAX_CONTENT_LENGTH // (1024 * 1024)
        return jsonify({"success": False, "message": f"The file is too large (maximum {limit_mb} MB)."}), 413

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        return jsonify({"success": False, "message": error.description}), error.code

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        # The details go to the server log only - never to the browser.
        logger.exception("Unexpected error: %s", type(error).__name__)
        return jsonify({"success": False, "message": "Something went wrong on the server. Please try again."}), 500

    # Try to create the constraints/indexes at start-up. If Neo4j is not ready
    # yet the app still starts and shows a clear message in the browser.
    try:
        db.ensure_schema()
        logger.info("Connected to Neo4j and the schema is ready.")
    except DatabaseError as exc:
        logger.warning("Neo4j is not available yet: %s", exc.message)

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host=Config.HOST, port=Config.PORT, debug=Config.DEBUG)
