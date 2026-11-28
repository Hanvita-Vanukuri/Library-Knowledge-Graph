# Library Knowledge Graph

A web application that turns a CSV file of books into a **knowledge graph** in **Neo4j**, connecting
**Books, Authors, Genres and Publishers**. You can import data, add books, search the graph, browse
all books and see the relationships drawn as a live graph.

Built with **Python + Flask**, the **official Neo4j Python driver** and plain **HTML / CSS / JavaScript**.

---

## 1. Features

- **Dashboard** with live counts of Books, Authors, Genres, Publishers and Relationships (read from Neo4j, never hardcoded)
- **CSV import** by upload or from the `data/` folder, with validation and a full report (file name, total rows, imported, duplicates skipped, failed rows with reasons)
- **Flexible CSV columns** - `book_title`, `author_name`, `publisher_name`, `publication_year` and similar names are recognised automatically
- **Add Book** form that stores the book, author, genre and publisher in Neo4j
- **Search** by author, genre, publisher or ISBN (author/genre/publisher searches are case-insensitive and accept part of a name)
- **Browse all books** in a table: Title | Author | Genre | Publisher | ISBN | Year
- **Graph visualization** drawn from real Neo4j data (drag nodes, click a node to highlight its connections)
- **REST API** with JSON responses and proper HTTP status codes
- **Friendly errors** - no passwords or stack traces are ever shown in the browser

## 2. Technology stack

| Layer | Technology |
|---|---|
| Frontend | HTML5, CSS3, vanilla JavaScript (graph is drawn with SVG - no extra library needed) |
| Backend | Python 3.9+, Flask |
| Database | Neo4j (5.x recommended) |
| Driver | Official `neo4j` Python driver |
| Data processing | Python `csv` module |
| Configuration | `python-dotenv` (reads `.env`) |

## 3. Architecture

```
Browser (index.html + style.css + script.js)
        |  fetch() JSON requests
        v
Flask routes   (routes/)      -> receive requests, return JSON + HTTP status codes
        |
Services       (services/)    -> validation, CSV import, graph building
        |
Cypher queries (queries/)     -> every query, parameterized, in one file
        |
Neo4j driver   (database/)    -> connection, error translation, constraints
        v
Neo4j database
```

Each layer only talks to the one below it, which makes the project easy to explain.

## 4. Knowledge graph model

```
(:Author {name}) -[:WROTE]-> (:Book {title, isbn, publicationYear})
(:Book) -[:HAS_GENRE]-> (:Genre {name})
(:Book) -[:PUBLISHED_BY]-> (:Publisher {name})
```

```
George Orwell
      |
    WROTE
      |
     1984
    /    \
HAS_GENRE  PUBLISHED_BY
   |          |
Science     Penguin
Fiction
```

**Constraints created automatically** when the app starts (they also create indexes):

- `Book.isbn` is unique
- `Author.name`, `Genre.name`, `Publisher.name` are unique
- an extra index on `Book.title`

**Avoiding duplicates:** every write uses `MERGE`, which means "find this node/relationship, or create it
if it does not exist". Importing the same file twice does not create duplicate nodes or relationships.
A book is identified by its **ISBN**.

## 5. Folder structure

```
Library-Knowledge-Graph/
├── app.py                    Flask app: starts the server, registers routes, error handlers
├── requirements.txt          Python dependencies
├── README.md                 This file
├── .env.example              Template for your Neo4j settings
├── .gitignore
├── config/config.py          Reads settings from .env
├── database/neo4j_connection.py   Neo4j driver, safe error messages, constraints
├── routes/
│   ├── books.py              POST /api/books, GET /api/books
│   ├── search.py             search by author / genre / publisher / ISBN
│   ├── upload.py             CSV upload and data-folder import
│   └── statistics.py         /api/statistics, /api/graph, /api/health
├── services/
│   ├── book_service.py       validation, add book, search
│   ├── csv_service.py        CSV reading, column mapping, row-by-row import
│   └── graph_service.py      statistics and graph data
├── queries/cypher_queries.py All Cypher queries
├── templates/index.html      The single web page
├── static/css/style.css      Styling
├── static/js/script.js       Frontend logic and graph drawing
├── data/sample_books.csv     Sample dataset (25 books)
└── uploads/                  Uploaded CSV files are stored here
```

## 6. Neo4j setup

Choose **one** option.

**Option A - Neo4j Desktop (local, easiest for a demo)**

1. Download and install Neo4j Desktop from <https://neo4j.com/download/>.
2. Create a new project, then **Add > Local DBMS**. Choose a password and remember it (example: `library123`).
3. Click **Start** and wait until the status is *Active*.
4. Your settings are:
   - `NEO4J_URI=bolt://localhost:7687`
   - `NEO4J_USERNAME=neo4j`
   - `NEO4J_PASSWORD=` the password you chose

**Option B - Neo4j Aura Free (cloud)**

1. Create a free instance at <https://neo4j.com/cloud/aura/>.
2. **Download the credentials file** when it is shown (the password is displayed only once).
3. Use the values from that file:
   - `NEO4J_URI=neo4j+s://xxxxxxxx.databases.neo4j.io`
   - `NEO4J_USERNAME=neo4j` (or the username in the file)
   - `NEO4J_PASSWORD=` the generated password

**Option C - Neo4j Community Server / Docker**

```
docker run -d --name neo4j -p 7474:7474 -p 7687:7687 -e NEO4J_AUTH=neo4j/library123 neo4j:5
```

Then use `NEO4J_URI=bolt://localhost:7687`, `NEO4J_USERNAME=neo4j`, `NEO4J_PASSWORD=library123`.

## 7. Installation and running

Python 3.9 or newer is required. Open a terminal **inside the project folder**.

**Windows (PowerShell or Command Prompt)**

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

**macOS / Linux**

```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Open `.env` in any text editor and fill in your values, for example:

```
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=library123
```

Start the application:

```
python app.py
```

Open <http://127.0.0.1:5000> in your browser. A green banner says **Connected to Neo4j**.

> If you change `.env`, stop the app (Ctrl+C) and run `python app.py` again.

## 8. CSV format

The file needs a header row with these columns:

```
title,author,genre,publisher,isbn,year
1984,George Orwell,Science Fiction,Penguin,9780451524935,1949
Animal Farm,George Orwell,Political Fiction,Penguin,9780451526342,1945
Dune,Frank Herbert,Science Fiction,Chilton Books,9780441172719,1965
```

Rules:

- All six columns are required for every row.
- **ISBN**: 10 or 13 digits (hyphens allowed; ISBN-10 may end in `X`). Each ISBN identifies one book.
- **Year**: a 4-digit year (1000 up to next year).
- Separators `,` `;` tab and `|` are detected automatically. UTF-8 and Excel (Windows) encodings both work.
- Maximum upload size: 5 MB.

**Recognised alternative column names** (case and spaces/hyphens ignored):

| Required | Also accepted |
|---|---|
| title | book_title, book_name, name, book |
| author | author_name, authors, writer, book_author |
| genre | genres, category, book_genre, subject |
| publisher | publisher_name, publishing_house, publications |
| isbn | isbn13, isbn_13, isbn10, isbn_10, isbn_number |
| year | publication_year, published_year, year_published, pub_year, published |

To support a different column name, add it to the matching list in `COLUMN_ALIASES` at the top of
`services/csv_service.py`. If the columns cannot be mapped, the app shows exactly which ones are missing.

> **Excel tip:** long ISBNs can turn into `9.78E+12` when a CSV is saved from Excel. Format the ISBN
> column as **Text** before saving. The app reports such rows as invalid instead of crashing.

## 9. How to import a CSV

**Upload:** go to **Import CSV**, click *Choose CSV File*, select your file, press **Upload CSV**.

**From the data folder:** copy your file into the `data/` folder, reload the page, pick it in the
drop-down under *Or import a file from the data folder* and press **Import Selected File**.

The result panel shows file name, total rows, successfully imported, duplicates skipped, failed rows
and the reason for each failed row. Bad rows never stop the import. The dashboard, table and graph
refresh automatically afterwards.

## 10. How to search

Open **Search**, pick a tab (Author, Genre, Publisher, ISBN), type a value and press **Search**.

| Search | Example input | Result |
|---|---|---|
| Author | `George Orwell` (or `orwell`) | 1984, Animal Farm |
| Genre | `Science Fiction` | all science fiction books |
| Publisher | `Penguin` | all books from Penguin publishers |
| ISBN | `9780451524935` | Title, Author, Genre, Publisher, ISBN, Year |

If nothing matches you get a friendly "No books found" message.

## 11. Cypher queries used

All queries live in `queries/cypher_queries.py` and use parameters (`$author`, `$isbn`, ...), never string joining.

```cypher
// Books by author
MATCH (a:Author {name: $author})-[:WROTE]->(b:Book)
RETURN b

// Books by genre
MATCH (b:Book)-[:HAS_GENRE]->(g:Genre {name: $genre})
RETURN b

// Books by publisher
MATCH (b:Book)-[:PUBLISHED_BY]->(p:Publisher {name: $publisher})
RETURN b

// Book by ISBN
MATCH (b:Book {isbn: $isbn})
RETURN b
```

The application uses extended versions of these: they match case-insensitively on part of a name
(`WHERE toLower(a.name) CONTAINS toLower($author)`) and return the **complete book information**:

```cypher
MATCH (b:Book {isbn: $isbn})
OPTIONAL MATCH (a:Author)-[:WROTE]->(b)
OPTIONAL MATCH (b)-[:HAS_GENRE]->(g:Genre)
OPTIONAL MATCH (b)-[:PUBLISHED_BY]->(p:Publisher)
RETURN b.title AS title, collect(DISTINCT a.name) AS authors,
       collect(DISTINCT g.name) AS genres, collect(DISTINCT p.name) AS publishers,
       b.isbn AS isbn, b.publicationYear AS year
```

Adding a book (MERGE avoids duplicates):

```cypher
MERGE (b:Book {isbn: $isbn})
  ON CREATE SET b.title = $title, b.publicationYear = $year
MERGE (a:Author {name: $author})
MERGE (g:Genre {name: $genre})
MERGE (p:Publisher {name: $publisher})
MERGE (a)-[:WROTE]->(b)
MERGE (b)-[:HAS_GENRE]->(g)
MERGE (b)-[:PUBLISHED_BY]->(p)
```

Statistics:

```cypher
MATCH (b:Book) WITH count(b) AS books
MATCH (a:Author) WITH books, count(a) AS authors
MATCH (g:Genre) WITH books, authors, count(g) AS genres
MATCH (p:Publisher) WITH books, authors, genres, count(p) AS publishers
MATCH ()-[r]->() WITH books, authors, genres, publishers, count(r) AS relationships
RETURN books, authors, genres, publishers, relationships
```

You can also look at the graph yourself in **Neo4j Browser** (<http://localhost:7474> for a local install):

```cypher
MATCH (n) RETURN n LIMIT 100
```

## 12. API documentation

All responses are JSON. Successful responses contain `"success": true`; errors contain `"success": false` and a `message`.

| Method | Endpoint | Description | Status codes |
|---|---|---|---|
| POST | `/api/books` | Add a book. Body: `{"title","author","genre","publisher","isbn","year"}` | 201 created, 400 invalid, 409 duplicate ISBN, 503 database down |
| GET | `/api/books` | List all books | 200, 503 |
| GET | `/api/books/author/<name>` | Books by author | 200 (empty list + message if none), 400, 503 |
| GET | `/api/books/genre/<name>` | Books by genre | 200, 400, 503 |
| GET | `/api/books/publisher/<name>` | Books by publisher | 200, 400, 503 |
| GET | `/api/books/isbn/<isbn>` | One book by ISBN | 200, 400 invalid ISBN, 404 not found, 503 |
| POST | `/api/upload` | Upload a CSV (multipart form field `file`) | 200 report, 400 bad file, 413 too large, 503 |
| GET | `/api/data-files` | CSV files found in `data/` | 200 |
| POST | `/api/import-data-file` | Import a file from `data/`. Body: `{"filename": "sample_books.csv"}` | 200, 400, 404, 503 |
| GET | `/api/statistics` | Live counts: books, authors, genres, publishers, relationships | 200, 503 |
| GET | `/api/graph?limit=40` | Nodes and edges for the graph (limit 1-200 books) | 200, 503 |
| GET | `/api/health` | Checks the Neo4j connection | 200, 503 |

Example:

```
curl http://127.0.0.1:5000/api/books/author/George%20Orwell
```

## 13. Troubleshooting

| Problem | Solution |
|---|---|
| Red banner: *Neo4j is not configured* | `.env` is missing or empty. Copy `.env.example` to `.env` and fill in all three values. |
| *Neo4j rejected the login* | Wrong username or password in `.env`. For Aura, use the password from the credentials file. |
| *Cannot connect to Neo4j* | The database is not started, or `NEO4J_URI` is wrong. Desktop: start the DBMS. Local URI is `bolt://localhost:7687`; Aura URIs start with `neo4j+s://`. |
| `ModuleNotFoundError` | The virtual environment is not active, or `pip install -r requirements.txt` was not run. |
| Port 5000 already in use | Add `FLASK_PORT=5001` to `.env`, restart, and open `http://127.0.0.1:5001`. |
| *Missing required column(s)* on upload | Rename your CSV headers to `title, author, genre, publisher, isbn, year` or one of the accepted alternatives. |
| Many rows "Invalid ISBN" | Excel converted the ISBN to scientific notation; format the column as Text and save again. |
| Changes in `.env` ignored | Stop and restart `python app.py`. |
| Graph looks crowded | Lower the *Books shown* number above the graph. |

The terminal running `python app.py` shows technical details for debugging; the browser never does.

## 14. Demo procedure (about 5 minutes)

1. Start Neo4j, then run `python app.py` and open the page. Point out the green *Connected to Neo4j* banner.
2. **Dashboard** is all zeros on an empty database - explain it is read live from Neo4j.
3. **Import CSV**: upload `data/sample_books.csv` (or your own). Show the result panel.
4. Dashboard now shows the counts. Upload the same file again: everything is a skipped duplicate (MERGE / unique ISBN).
5. Upload a CSV with a bad row to show the error report (failed rows with reasons).
6. **Add Book**: add one book, then show it in **Browse**.
7. **Search**: author `George Orwell`, genre `Science Fiction`, publisher `Penguin`, ISBN `9780451524935`, and one search with no result.
8. **Graph**: drag a node, click an author to highlight their books, genres and publishers.
9. In Neo4j Browser run `MATCH (n) RETURN n LIMIT 100` to show the same graph in the database.

## 15. Viva questions and answers

**What is a knowledge graph?**
A way of storing information as *entities* (nodes) and the *relationships* between them, so facts are connected and can be queried by following links. Here: books, authors, genres and publishers.

**Why Neo4j instead of a relational database?**
Relationships are first-class and stored directly, so questions like "all books by authors who write science fiction" are simple traversals instead of multi-table JOINs.

**What are nodes, relationships and properties?**
Nodes are entities (`Book`, `Author`, `Genre`, `Publisher`), relationships are labelled directed links (`WROTE`, `HAS_GENRE`, `PUBLISHED_BY`), properties are key-value data on them (`title`, `isbn`, `publicationYear`, `name`).

**What is Cypher?**
Neo4j's query language. It draws patterns with ASCII art: `(a:Author)-[:WROTE]->(b:Book)`.

**What is the difference between CREATE and MERGE?**
`CREATE` always makes a new node. `MERGE` matches an existing one or creates it if missing, so it prevents duplicates.

**How do you avoid duplicates in this project?**
Uniqueness constraints on ISBN and on the author, genre and publisher names, plus `MERGE` for every node and relationship. A book that already exists is reported as a skipped duplicate.

**Why are constraints and indexes used?**
A uniqueness constraint guarantees no two nodes share the same key and also creates an index, which makes lookups by ISBN or name fast.

**What are parameterized queries and why use them?**
Values are passed separately (`$author`) instead of being inserted into the query text. This prevents Cypher injection and lets Neo4j reuse query plans.

**How does the CSV import work?**
The file is decoded, the delimiter detected, headers mapped to the standard names, then each row is validated (required fields, ISBN, year) and written with MERGE. Invalid rows are collected with reasons; valid rows continue.

**How are different column names handled?**
`COLUMN_ALIASES` in `csv_service.py` maps names like `book_title` to `title`. If a required column cannot be found, a clear error lists what is missing.

**Why is the project split into routes, services, queries and database?**
Separation of concerns: routes handle HTTP, services hold the logic, queries hold Cypher, database handles the connection. Each part can be understood and changed independently.

**What is a REST API?**
An HTTP interface where URLs identify resources and methods (GET, POST) describe the action; responses are JSON with meaningful status codes (201 created, 400 bad input, 404 not found, 409 conflict).

**How are credentials kept safe?**
They live only in `.env`, which is read by `python-dotenv` and excluded from version control by `.gitignore`. Error messages shown to users never include passwords or stack traces.

**How is the graph visualization built?**
`/api/graph` returns nodes and edges from a Cypher query. JavaScript runs a small force-directed layout and draws SVG circles and lines. No external library, so it works offline.

**How could the project be extended?**
See the next section.

## 16. Future enhancements

- Edit and delete books; support several authors or genres per book
- Recommendations ("readers who like this author also like...") using graph traversals
- Shortest-path and "related books" queries (books sharing author, genre or publisher)
- User accounts, borrowing history and member nodes
- Export search results to CSV
- Pagination and sorting for very large libraries
- Login protection for the import and add-book features
- Automated tests and Docker Compose for one-command setup

---

*Sample data note:* `data/sample_books.csv` contains well-known books for demonstration. Publisher names and ISBNs
are illustrative and may differ from specific editions.
