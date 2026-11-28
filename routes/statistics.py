"""Dashboard statistics, graph data and a health check."""

from flask import Blueprint, jsonify, request

from config import Config
from database import db
from services import graph_service

statistics_bp = Blueprint("statistics", __name__, url_prefix="/api")


@statistics_bp.route("/statistics", methods=["GET"])
def statistics():
    stats = graph_service.get_statistics()
    return jsonify({"success": True, "statistics": stats}), 200


@statistics_bp.route("/graph", methods=["GET"])
def graph():
    limit = request.args.get("limit", Config.GRAPH_DEFAULT_LIMIT)
    data = graph_service.get_graph(limit)
    message = "" if data["nodes"] else "The graph is empty. Import a CSV file or add a book first."
    return jsonify({"success": True, **data, "message": message}), 200


@statistics_bp.route("/health", methods=["GET"])
def health():
    db.check_connection()
    return jsonify({"success": True, "message": "Connected to Neo4j."}), 200
