"""CSV import endpoints: upload a file, or import a file from the data folder."""

from datetime import datetime

from flask import Blueprint, jsonify, request
from werkzeug.utils import secure_filename

from config import Config
from database import db
from services import csv_service
from services.csv_service import CsvFormatError

upload_bp = Blueprint("upload", __name__, url_prefix="/api")


def _run_import(path, display_name):
    db.ensure_schema()
    report = csv_service.import_csv_file(path, display_name)
    report["success"] = True
    report["message"] = (
        f"Import finished: {report['imported']} imported, "
        f"{report['duplicates']} duplicate(s) skipped, {report['failed']} failed."
    )
    return jsonify(report), 200


@upload_bp.route("/upload", methods=["POST"])
def upload_csv():
    if "file" not in request.files:
        return jsonify({"success": False, "message": "No file was sent. Choose a CSV file first."}), 400

    file = request.files["file"]
    if not file or not file.filename:
        return jsonify({"success": False, "message": "No file selected. Choose a CSV file first."}), 400

    original_name = file.filename
    safe_name = secure_filename(original_name)
    extension = "." + safe_name.rsplit(".", 1)[-1].lower() if "." in safe_name else ""
    if extension not in Config.ALLOWED_EXTENSIONS:
        return jsonify({"success": False, "message": "Only .csv files are allowed."}), 400

    Config.UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    saved_path = Config.UPLOAD_FOLDER / f"{stamp}_{safe_name}"
    try:
        file.save(saved_path)
    except OSError:
        return jsonify({"success": False, "message": "The file could not be saved on the server."}), 500

    try:
        return _run_import(saved_path, original_name)
    except CsvFormatError as exc:
        return jsonify({"success": False, "fileName": original_name, "message": str(exc)}), 400


@upload_bp.route("/data-files", methods=["GET"])
def list_data_files():
    """List the CSV files placed in the data/ folder."""
    Config.DATA_FOLDER.mkdir(parents=True, exist_ok=True)
    files = sorted(p.name for p in Config.DATA_FOLDER.glob("*.csv") if p.is_file())
    return jsonify({"success": True, "files": files}), 200


@upload_bp.route("/import-data-file", methods=["POST"])
def import_data_file():
    """Import a CSV that already sits in the data/ folder."""
    payload = request.get_json(silent=True) or {}
    requested = secure_filename(str(payload.get("filename", "")))
    if not requested or not requested.lower().endswith(".csv"):
        return jsonify({"success": False, "message": "Choose a .csv file from the data folder."}), 400

    path = Config.DATA_FOLDER / requested
    if not path.is_file():
        return jsonify({"success": False, "message": f"File '{requested}' was not found in the data folder."}), 404

    try:
        return _run_import(path, requested)
    except CsvFormatError as exc:
        return jsonify({"success": False, "fileName": requested, "message": str(exc)}), 400
