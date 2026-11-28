"""Endpoints for adding a book and listing all books."""

from flask import Blueprint, jsonify, request

from services import book_service
from services.book_service import DuplicateBookError, ValidationError

books_bp = Blueprint("books", __name__, url_prefix="/api")


@books_bp.route("/books", methods=["POST"])
def create_book():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"success": False, "message": "Please send the book details as JSON."}), 400

    try:
        book = book_service.add_book(data)
    except ValidationError as exc:
        return jsonify({"success": False, "message": " ".join(exc.errors), "errors": exc.errors}), 400
    except DuplicateBookError as exc:
        return jsonify({"success": False, "message": str(exc)}), 409

    return jsonify({"success": True, "message": f"Book '{book['title']}' added to the graph.", "book": book}), 201


@books_bp.route("/books", methods=["GET"])
def list_books():
    books = book_service.get_all_books()
    message = "" if books else "The library is empty. Import a CSV file or add a book first."
    return jsonify({"success": True, "count": len(books), "books": books, "message": message}), 200
