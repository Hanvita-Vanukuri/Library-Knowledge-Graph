"""Search endpoints: by author, genre, publisher and ISBN."""

from flask import Blueprint, jsonify

from services import book_service

search_bp = Blueprint("search", __name__, url_prefix="/api/books")


def _list_response(books, kind, value):
    if not value.strip():
        return jsonify({"success": False, "message": f"Please enter a {kind} name."}), 400
    message = "" if books else f"No books found for {kind} '{value}'."
    return jsonify({"success": True, "count": len(books), "books": books, "message": message}), 200


@search_bp.route("/author/<path:author_name>", methods=["GET"])
def books_by_author(author_name):
    if not author_name.strip():
        return _list_response([], "author", author_name)
    return _list_response(book_service.search_by_author(author_name), "author", author_name)


@search_bp.route("/genre/<path:genre_name>", methods=["GET"])
def books_by_genre(genre_name):
    if not genre_name.strip():
        return _list_response([], "genre", genre_name)
    return _list_response(book_service.search_by_genre(genre_name), "genre", genre_name)


@search_bp.route("/publisher/<path:publisher_name>", methods=["GET"])
def books_by_publisher(publisher_name):
    if not publisher_name.strip():
        return _list_response([], "publisher", publisher_name)
    return _list_response(book_service.search_by_publisher(publisher_name), "publisher", publisher_name)


@search_bp.route("/isbn/<isbn>", methods=["GET"])
def book_by_isbn(isbn):
    normalized = book_service.normalize_isbn(isbn)
    if not book_service.is_valid_isbn(normalized):
        return (
            jsonify({"success": False, "message": "Invalid ISBN. Enter 10 or 13 digits (hyphens are allowed)."}),
            400,
        )
    book = book_service.get_book_by_isbn(normalized)
    if book is None:
        return jsonify({"success": False, "message": f"No book found with ISBN {normalized}."}), 404
    return jsonify({"success": True, "count": 1, "book": book, "books": [book], "message": ""}), 200
