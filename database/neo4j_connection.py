"""Neo4j connection handling.

One shared driver is created lazily the first time the database is needed.
Every Neo4j problem is converted into a DatabaseError that carries a
user-friendly message, so passwords and stack traces never reach the browser.
"""

import logging

from neo4j import GraphDatabase
from neo4j.exceptions import (
    AuthError,
    ConfigurationError,
    Neo4jError,
    ServiceUnavailable,
)

from config import Config
from queries import cypher_queries as q

logger = logging.getLogger(__name__)


class DatabaseError(Exception):
    """A database problem with a message that is safe to show to the user."""

    def __init__(self, message, status_code=503):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class Neo4jConnection:
    def __init__(self):
        self._driver = None
        self._schema_ready = False

    # ------------------------------------------------------------------ driver
    def _get_driver(self):
        if self._driver is not None:
            return self._driver

        if not (Config.NEO4J_URI and Config.NEO4J_USERNAME and Config.NEO4J_PASSWORD):
            raise DatabaseError(
                "Neo4j is not configured. Copy .env.example to .env and fill in "
                "NEO4J_URI, NEO4J_USERNAME and NEO4J_PASSWORD, then restart the app."
            )

        driver = None
        try:
            driver = GraphDatabase.driver(
                Config.NEO4J_URI, auth=(Config.NEO4J_USERNAME, Config.NEO4J_PASSWORD)
            )
            driver.verify_connectivity()
        except AuthError:
            self._close_quietly(driver)
            raise DatabaseError(
                "Neo4j rejected the login. Check NEO4J_USERNAME and NEO4J_PASSWORD in your .env file."
            )
        except (ServiceUnavailable, ConfigurationError, OSError, ValueError) as exc:
            logger.warning("Neo4j connection failed: %s", type(exc).__name__)
            self._close_quietly(driver)
            raise DatabaseError(
                "Cannot connect to Neo4j. Make sure the database is running and "
                "NEO4J_URI in your .env file is correct."
            )
        except Neo4jError as exc:
            logger.warning("Neo4j error while connecting: %s", type(exc).__name__)
            self._close_quietly(driver)
            raise DatabaseError("Neo4j returned an error while connecting. Check your .env settings.")

        self._driver = driver
        return self._driver

    @staticmethod
    def _close_quietly(driver):
        if driver is not None:
            try:
                driver.close()
            except Exception:  # noqa: BLE001 - nothing useful to do here
                pass

    def reset(self):
        """Drop the driver so the next request reconnects from scratch."""
        self._close_quietly(self._driver)
        self._driver = None
        self._schema_ready = False

    def close(self):
        self.reset()

    # ------------------------------------------------------------------- query
    def run(self, query, parameters=None, write=False):
        """Run one parameterized Cypher query and return a list of dicts."""
        driver = self._get_driver()

        def work(tx):
            return [record.data() for record in tx.run(query, parameters or {})]

        try:
            with driver.session(database=Config.NEO4J_DATABASE) as session:
                if write:
                    return session.execute_write(work)
                return session.execute_read(work)
        except AuthError:
            self.reset()
            raise DatabaseError(
                "Neo4j rejected the login. Check NEO4J_USERNAME and NEO4J_PASSWORD in your .env file."
            )
        except ServiceUnavailable:
            self.reset()
            raise DatabaseError("The connection to Neo4j was lost. Make sure the database is running.")
        except Neo4jError as exc:
            logger.error("Neo4j query failed: %s %s", type(exc).__name__, getattr(exc, "code", ""))
            raise DatabaseError(
                "The database could not process the request. Please try again.", status_code=500
            )

    # ------------------------------------------------------------------ schema
    def ensure_schema(self):
        """Create constraints and indexes (safe to call many times)."""
        if self._schema_ready:
            return
        for statement in q.SCHEMA_STATEMENTS:
            self.run(statement, write=True)
        self._schema_ready = True

    def check_connection(self):
        """Return True if Neo4j answers a trivial query (raises DatabaseError otherwise)."""
        self.run(q.PING)
        return True


db = Neo4jConnection()
