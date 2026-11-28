"""Book logic: validation, adding books and searching.

Routes call these functions; these functions call Neo4j through `db`.
"""

import re
from datetime import date

from config import Config
from database import db
from queries import cypher_queries as q

MAX_TEXT_LENGTH = 255
MIN_YEAR = 1000


class ValidationError(Exception):
    """The submitted book data is not valid. `errors` is a list of messages."""

    def __init__(self, errors):
        super().__init__("; ".join(errors))
        self.errors = errors


class DuplicateBookError(Exception):
    """A book with the same ISBN already exists in the graph."""

    def __init__(self, isbn):
        super().__init__(f"A book with ISBN {isbn} already exists.")
        self.isbn = isbn


# ----------------------------------------------------------------- cleaning
def clean_text(value):
    """Trim the text and collapse repeated spaces."""
    return re.sub(r"\s+", " ", str(value if value is not None else "")).strip()


def normalize_isbn(value):
    """Remove spaces/hyphens, upper-case a trailing X and drop a '.0' added by spreadsheets."""
    text = clean_text(value)
    if re.fullmatch(r"\d+\.0", text):
        text = text[:-2]
    return re.sub(r"[\s-]", "", text).upper()


def is_valid_isbn(isbn):
    """ISBN-13 (13 digits) or ISBN-10 (9 digits + digit or X)."""
    return bool(re.fullmatch(r"\d{13}", isbn) or re.fullmatch(r"\d{9}[\dX]", isbn))


def parse_year(value):
    """Return the year as int, or None if it is not a sensible year."""
    text = clean_text(value)
    if re.fullmatch(r"\d+\.0", text):
        text = text[:-2]
    if not re.fullmatch(r"\d{1,4}", text):
        return None
    year = int(text)
    if year < MIN_YEAR or year > date.today().year + 1:
        return None
    return year


def validate_book(data):
    """Validate raw book data. Returns (cleaned_book, errors)."""
    data = data or {}
    errors = []

    title = clean_text(data.get("title"))
    author = clean_text(data.get("author"))
    genre = clean_text(data.get("genre"))
    publisher = clean_text(data.get("publisher"))
    isbn = normalize_isbn(data.get("isbn"))
    raw_year = data.get("year")

    for label, value in (
        ("Title", title),
        ("Author", author),
        ("Genre", genre),
        ("Publisher", publisher),
    ):
        if not value:
            errors.append(f"{label} is required.")
        elif len(value) > MAX_TEXT_LENGTH:
            errors.append(f"{label} is too long (maximum {MAX_TEXT_LENGTH} characters).")

    if not isbn:
        errors.append("ISBN is required.")
    elif not is_valid_isbn(isbn):
        errors.append(f"Invalid ISBN '{isbn}': use 10 or 13 digits (hyphens are allowed).")

    year = None
    if clean_text(raw_year) == "":
        errors.append("Publication year is required.")
    else:
        year = parse_year(raw_year)
        if year is None:
            errors.append(
                f"Invalid year '{clean_text(raw_year)}': use a 4-digit year between "
                f"{MIN_YEAR} and {date.today().year + 1}."
            )

    cleaned = {
        "title": title,
        "author": author,
        "genre": genre,
        "publisher": publisher,
        "isbn": isbn,
        "year": year,
    }
    return cleaned, errors


# ------------------------------------------------------------------ writing
def add_book(data):
    """Validate a book and store it (with its author, genre and publisher) in Neo4j.

    Raises ValidationError, DuplicateBookError or DatabaseError.
    """
    cleaned, errors = validate_book(data)
    if errors:
        raise ValidationError(errors)

    db.ensure_schema()

    if db.run(q.BOOK_EXISTS, {"isbn": cleaned["isbn"]}):
        raise DuplicateBookError(cleaned["isbn"])

    db.run(q.ADD_BOOK, cleaned, write=True)
    return cleaned


# ------------------------------------------------------------------ reading
def _format_rows(rows):
    """Turn query rows into simple dicts the frontend can show."""
    books = []
    for row in rows:
        books.append(
            {
                "title": row["title"],
                "author": ", ".join(row["authors"]),
                "genre": ", ".join(row["genres"]),
                "publisher": ", ".join(row["publishers"]),
                "isbn": row["isbn"],
                "year": row["year"],
            }
        )
    return books


def _limit():
    return {"limit": Config.MAX_RESULTS}


def get_all_books():
    return _format_rows(db.run(q.ALL_BOOKS, _limit()))


def search_by_author(author):
    return _format_rows(db.run(q.BOOKS_BY_AUTHOR, {"author": clean_text(author), **_limit()}))


def search_by_genre(genre):
    return _format_rows(db.run(q.BOOKS_BY_GENRE, {"genre": clean_text(genre), **_limit()}))


def search_by_publisher(publisher):
    return _format_rows(db.run(q.BOOKS_BY_PUBLISHER, {"publisher": clean_text(publisher), **_limit()}))


def get_book_by_isbn(isbn):
    rows = db.run(q.BOOK_BY_ISBN, {"isbn": normalize_isbn(isbn), **_limit()})
    books = _format_rows(rows)
    return books[0] if books else None
