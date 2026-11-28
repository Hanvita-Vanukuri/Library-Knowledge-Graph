"""CSV import: read, validate, map columns and load every row into Neo4j."""

import csv
import io
import re
from pathlib import Path

from services import book_service
from services.book_service import DuplicateBookError, ValidationError

# ---------------------------------------------------------------------------
# Column mapping. To support another column name in your CSV, just add it to
# the matching list below (use lower-case, with underscores instead of spaces).
# ---------------------------------------------------------------------------
COLUMN_ALIASES = {
    "title": ["title", "book_title", "book_name", "name", "book"],
    "author": ["author", "author_name", "authors", "writer", "book_author"],
    "genre": ["genre", "genres", "category", "book_genre", "subject"],
    "publisher": ["publisher", "publisher_name", "publishing_house", "publications"],
    "isbn": ["isbn", "isbn13", "isbn_13", "isbn10", "isbn_10", "isbn_number"],
    "year": ["year", "publication_year", "published_year", "year_published", "pub_year", "published"],
}

REQUIRED_COLUMNS = list(COLUMN_ALIASES.keys())
MAX_REPORTED_ITEMS = 200


class CsvFormatError(Exception):
    """The CSV file itself cannot be used (empty, unreadable, missing columns)."""


def _normalize_header(name):
    return re.sub(r"[\s\-]+", "_", (name or "").strip().lower())


def _decode(raw_bytes):
    if b"\x00" in raw_bytes:
        raise CsvFormatError("This does not look like a text CSV file (it contains binary data).")
    for encoding in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return raw_bytes.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise CsvFormatError("The file encoding is not supported. Please save the CSV as UTF-8.")


def _detect_delimiter(text):
    sample = text[:4096]
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except csv.Error:
        return ","


def _build_column_map(fieldnames):
    """Return {standard_name: actual_header} or raise CsvFormatError with a clear message."""
    normalized = {}
    for header in fieldnames:
        if header is not None:
            normalized.setdefault(_normalize_header(header), header)

    mapping = {}
    for standard, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in normalized:
                mapping[standard] = normalized[alias]
                break

    missing = [name for name in REQUIRED_COLUMNS if name not in mapping]
    if missing:
        found = ", ".join(h for h in fieldnames if h) or "(none)"
        raise CsvFormatError(
            "Missing required column(s): " + ", ".join(missing) + ". "
            "Required columns are: " + ", ".join(REQUIRED_COLUMNS) + ". "
            f"Columns found in your file: {found}. "
            "Common alternatives such as book_title, author_name, publisher_name and "
            "publication_year are also accepted."
        )
    return mapping


def import_csv_file(path, display_name=None):
    """Import one CSV file. Returns a report dictionary.

    Raises CsvFormatError for an unusable file and DatabaseError if Neo4j fails.
    Bad individual rows never stop the import - they are listed in the report.
    """
    path = Path(path)
    file_name = display_name or path.name

    try:
        raw = path.read_bytes()
    except OSError:
        raise CsvFormatError("The uploaded file could not be read.")

    if not raw.strip():
        raise CsvFormatError("The CSV file is empty.")

    text = _decode(raw)
    delimiter = _detect_delimiter(text)

    try:
        reader = csv.DictReader(io.StringIO(text, newline=""), delimiter=delimiter)
        fieldnames = reader.fieldnames
    except csv.Error:
        raise CsvFormatError("The file is not a valid CSV.")

    if not fieldnames:
        raise CsvFormatError("The CSV file has no header row.")

    column_map = _build_column_map(fieldnames)

    report = {
        "fileName": file_name,
        "totalRows": 0,
        "imported": 0,
        "duplicates": 0,
        "failed": 0,
        "errors": [],
        "duplicateDetails": [],
        "columnMapping": column_map,
        "truncated": False,
    }

    row_number = 1  # the header is line 1
    try:
        for row in reader:
            row_number = reader.line_num  # real line number in the file (blank lines included)
            values = {std: row.get(actual) for std, actual in column_map.items()}

            # Skip completely blank lines without counting them.
            if all(not (v or "").strip() for v in values.values()):
                continue

            report["totalRows"] += 1
            try:
                book_service.add_book(values)
                report["imported"] += 1
            except ValidationError as exc:
                report["failed"] += 1
                _add_limited(report, "errors", {"row": row_number, "reason": " ".join(exc.errors)})
            except DuplicateBookError as exc:
                report["duplicates"] += 1
                _add_limited(
                    report,
                    "duplicateDetails",
                    {"row": row_number, "reason": f"ISBN {exc.isbn} already exists - skipped."},
                )
    except csv.Error:
        raise CsvFormatError(f"The CSV is malformed near line {row_number}. Please check the file.")

    if report["totalRows"] == 0:
        raise CsvFormatError("The CSV file has a header but no data rows.")

    return report


def _add_limited(report, key, item):
    if len(report[key]) < MAX_REPORTED_ITEMS:
        report[key].append(item)
    else:
        report["truncated"] = True
