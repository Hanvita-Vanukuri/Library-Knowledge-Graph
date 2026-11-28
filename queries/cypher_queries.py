"""All Cypher queries used by the application, in one place.

Every query is PARAMETERIZED ($author, $genre, ...). Values are never pasted
into the query text, which keeps the queries safe from Cypher injection.

Graph model
-----------
(:Author {name})-[:WROTE]->(:Book {title, isbn, publicationYear})
(:Book)-[:HAS_GENRE]->(:Genre {name})
(:Book)-[:PUBLISHED_BY]->(:Publisher {name})
"""

# --------------------------------------------------------------------------
# Schema: constraints (uniqueness + automatic index) and extra indexes
# --------------------------------------------------------------------------
SCHEMA_STATEMENTS = [
    "CREATE CONSTRAINT book_isbn_unique IF NOT EXISTS FOR (b:Book) REQUIRE b.isbn IS UNIQUE",
    "CREATE CONSTRAINT author_name_unique IF NOT EXISTS FOR (a:Author) REQUIRE a.name IS UNIQUE",
    "CREATE CONSTRAINT genre_name_unique IF NOT EXISTS FOR (g:Genre) REQUIRE g.name IS UNIQUE",
    "CREATE CONSTRAINT publisher_name_unique IF NOT EXISTS FOR (p:Publisher) REQUIRE p.name IS UNIQUE",
    "CREATE INDEX book_title_index IF NOT EXISTS FOR (b:Book) ON (b.title)",
]

PING = "RETURN 1 AS ok"

# --------------------------------------------------------------------------
# Writing data (MERGE = "find it, or create it if it does not exist")
# --------------------------------------------------------------------------
BOOK_EXISTS = """
MATCH (b:Book {isbn: $isbn})
RETURN b.isbn AS isbn
LIMIT 1
"""

ADD_BOOK = """
MERGE (b:Book {isbn: $isbn})
  ON CREATE SET b.title = $title, b.publicationYear = $year
MERGE (a:Author {name: $author})
MERGE (g:Genre {name: $genre})
MERGE (p:Publisher {name: $publisher})
MERGE (a)-[:WROTE]->(b)
MERGE (b)-[:HAS_GENRE]->(g)
MERGE (b)-[:PUBLISHED_BY]->(p)
RETURN b.isbn AS isbn
"""

# --------------------------------------------------------------------------
# Reading data. Every book query ends with the same "complete book
# information" part, so all results have the same shape:
#   title | authors | genres | publishers | isbn | year
# --------------------------------------------------------------------------
_COMPLETE_BOOK_INFO = """
OPTIONAL MATCH (a:Author)-[:WROTE]->(b)
OPTIONAL MATCH (b)-[:HAS_GENRE]->(g:Genre)
OPTIONAL MATCH (b)-[:PUBLISHED_BY]->(p:Publisher)
RETURN b.title AS title,
       collect(DISTINCT a.name) AS authors,
       collect(DISTINCT g.name) AS genres,
       collect(DISTINCT p.name) AS publishers,
       b.isbn AS isbn,
       b.publicationYear AS year
ORDER BY title
LIMIT $limit
"""

# Browse all books
ALL_BOOKS = "MATCH (b:Book)" + _COMPLETE_BOOK_INFO

# Books by author   (simple form: MATCH (a:Author {name: $author})-[:WROTE]->(b:Book) RETURN b)
# The version below is case-insensitive and accepts part of a name ("orwell").
BOOKS_BY_AUTHOR = """
MATCH (a:Author)-[:WROTE]->(b:Book)
WHERE toLower(a.name) CONTAINS toLower($author)
WITH DISTINCT b
""" + _COMPLETE_BOOK_INFO

# Books by genre    (simple form: MATCH (b:Book)-[:HAS_GENRE]->(g:Genre {name: $genre}) RETURN b)
BOOKS_BY_GENRE = """
MATCH (b:Book)-[:HAS_GENRE]->(g:Genre)
WHERE toLower(g.name) CONTAINS toLower($genre)
WITH DISTINCT b
""" + _COMPLETE_BOOK_INFO

# Books by publisher (simple form: MATCH (b:Book)-[:PUBLISHED_BY]->(p:Publisher {name: $publisher}) RETURN b)
BOOKS_BY_PUBLISHER = """
MATCH (b:Book)-[:PUBLISHED_BY]->(p:Publisher)
WHERE toLower(p.name) CONTAINS toLower($publisher)
WITH DISTINCT b
""" + _COMPLETE_BOOK_INFO

# Book by ISBN      (simple form: MATCH (b:Book {isbn: $isbn}) RETURN b)
BOOK_BY_ISBN = "MATCH (b:Book {isbn: $isbn})" + _COMPLETE_BOOK_INFO

# --------------------------------------------------------------------------
# Statistics: one row with a count for every node type and relationship
# --------------------------------------------------------------------------
STATISTICS = """
MATCH (b:Book) WITH count(b) AS books
MATCH (a:Author) WITH books, count(a) AS authors
MATCH (g:Genre) WITH books, authors, count(g) AS genres
MATCH (p:Publisher) WITH books, authors, genres, count(p) AS publishers
MATCH ()-[r]->() WITH books, authors, genres, publishers, count(r) AS relationships
RETURN books, authors, genres, publishers, relationships
"""

# --------------------------------------------------------------------------
# Graph visualization: Author -> Book -> Genre / Publisher (first N books)
# --------------------------------------------------------------------------
GRAPH_DATA = """
MATCH (b:Book)
WITH b ORDER BY b.title LIMIT $limit
OPTIONAL MATCH (a:Author)-[:WROTE]->(b)
OPTIONAL MATCH (b)-[:HAS_GENRE]->(g:Genre)
OPTIONAL MATCH (b)-[:PUBLISHED_BY]->(p:Publisher)
RETURN b.title AS title, b.isbn AS isbn,
       a.name AS author, g.name AS genre, p.name AS publisher
"""
