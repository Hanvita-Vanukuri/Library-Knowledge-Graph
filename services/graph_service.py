"""Builds the node/edge data used by the graph visualization (real Neo4j data)."""

from config import Config
from database import db
from queries import cypher_queries as q


def _clamp_limit(limit):
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        limit = Config.GRAPH_DEFAULT_LIMIT
    return max(1, min(limit, Config.GRAPH_MAX_LIMIT))


def get_graph(limit=None):
    """Return {"nodes": [...], "edges": [...]} for the first `limit` books."""
    rows = db.run(q.GRAPH_DATA, {"limit": _clamp_limit(limit)})

    nodes = {}
    edges = {}

    def add_node(node_id, label, node_type):
        nodes.setdefault(node_id, {"id": node_id, "label": label, "type": node_type})

    def add_edge(source, target, label):
        edges.setdefault((source, target, label), {"from": source, "to": target, "label": label})

    for row in rows:
        book_id = f"book:{row['isbn']}"
        add_node(book_id, row["title"], "Book")

        if row["author"]:
            author_id = f"author:{row['author']}"
            add_node(author_id, row["author"], "Author")
            add_edge(author_id, book_id, "WROTE")

        if row["genre"]:
            genre_id = f"genre:{row['genre']}"
            add_node(genre_id, row["genre"], "Genre")
            add_edge(book_id, genre_id, "HAS_GENRE")

        if row["publisher"]:
            publisher_id = f"publisher:{row['publisher']}"
            add_node(publisher_id, row["publisher"], "Publisher")
            add_edge(book_id, publisher_id, "PUBLISHED_BY")

    return {"nodes": list(nodes.values()), "edges": list(edges.values())}


def get_statistics():
    """Return live counts for all node types and relationships."""
    rows = db.run(q.STATISTICS)
    if not rows:
        return {"books": 0, "authors": 0, "genres": 0, "publishers": 0, "relationships": 0}
    return rows[0]
