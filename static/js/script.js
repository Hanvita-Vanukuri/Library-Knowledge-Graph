/* Library Knowledge Graph - frontend logic (vanilla JavaScript) */

"use strict";

// ---------------------------------------------------------------------------
// Small helpers
// ---------------------------------------------------------------------------
const $ = (id) => document.getElementById(id);

async function api(path, options) {
    let response;
    try {
        response = await fetch(path, options);
    } catch (error) {
        return { ok: false, status: 0, data: { message: "Cannot reach the server. Is the Flask app still running?" } };
    }
    let data;
    try {
        data = await response.json();
    } catch (error) {
        data = { message: "The server sent an unexpected response." };
    }
    return { ok: response.ok, status: response.status, data: data };
}

function showMessage(elementId, text, type) {
    const box = $(elementId);
    if (!text) {
        box.classList.add("hidden");
        box.textContent = "";
        return;
    }
    box.className = "alert alert-" + type;
    box.textContent = text;
}

function setBusy(button, busy, busyText) {
    if (busy) {
        button.dataset.label = button.textContent;
        button.textContent = busyText;
        button.disabled = true;
    } else {
        button.textContent = button.dataset.label || button.textContent;
        button.disabled = false;
    }
}

// Builds table rows with textContent, so data from the CSV can never inject HTML.
function renderBooksTable(tbody, books) {
    tbody.textContent = "";
    if (!books.length) {
        const row = document.createElement("tr");
        const cell = document.createElement("td");
        cell.colSpan = 6;
        cell.className = "empty-cell";
        cell.textContent = "No books to show.";
        row.appendChild(cell);
        tbody.appendChild(row);
        return;
    }
    books.forEach((book) => {
        const row = document.createElement("tr");
        [book.title, book.author, book.genre, book.publisher, book.isbn, book.year].forEach((value) => {
            const cell = document.createElement("td");
            cell.textContent = value === null || value === undefined ? "" : value;
            row.appendChild(cell);
        });
        tbody.appendChild(row);
    });
}

function renderSimpleRows(tbody, items) {
    tbody.textContent = "";
    items.forEach((item) => {
        const row = document.createElement("tr");
        [item.row, item.reason].forEach((value) => {
            const cell = document.createElement("td");
            cell.textContent = value;
            row.appendChild(cell);
        });
        tbody.appendChild(row);
    });
}

function refreshEverything() {
    loadStatistics();
    loadBooks();
    loadGraph();
}

// ---------------------------------------------------------------------------
// Connection status
// ---------------------------------------------------------------------------
async function checkConnection() {
    const banner = $("connection-banner");
    const result = await api("/api/health");
    if (result.ok) {
        banner.className = "banner banner-ok";
        banner.textContent = "Connected to Neo4j.";
        return true;
    }
    banner.className = "banner banner-error";
    banner.textContent = result.data.message || "Cannot connect to Neo4j.";
    return false;
}

// ---------------------------------------------------------------------------
// Dashboard
// ---------------------------------------------------------------------------
async function loadStatistics() {
    const result = await api("/api/statistics");
    const ids = {
        books: "stat-books",
        authors: "stat-authors",
        genres: "stat-genres",
        publishers: "stat-publishers",
        relationships: "stat-relationships",
    };
    if (!result.ok) {
        Object.values(ids).forEach((id) => { $(id).textContent = "-"; });
        return;
    }
    Object.keys(ids).forEach((key) => {
        $(ids[key]).textContent = Number(result.data.statistics[key]).toLocaleString();
    });
}

// ---------------------------------------------------------------------------
// CSV import
// ---------------------------------------------------------------------------
function showImportResult(report) {
    $("import-result").classList.remove("hidden");
    $("res-file").textContent = report.fileName || "-";
    $("res-total").textContent = report.totalRows || 0;
    $("res-imported").textContent = report.imported || 0;
    $("res-duplicates").textContent = report.duplicates || 0;
    $("res-failed").textContent = report.failed || 0;

    const errors = report.errors || [];
    $("res-errors-wrap").classList.toggle("hidden", errors.length === 0);
    renderSimpleRows($("res-errors"), errors);
    $("res-truncated").classList.toggle("hidden", !report.truncated);

    const duplicates = report.duplicateDetails || [];
    $("res-duplicates-wrap").classList.toggle("hidden", duplicates.length === 0);
    renderSimpleRows($("res-duplicate-list"), duplicates);
}

function handleImportResponse(result) {
    if (result.ok) {
        showImportResult(result.data);
        const type = result.data.failed > 0 || result.data.imported === 0 ? "info" : "success";
        showMessage("import-message", result.data.message, type);
        refreshEverything();
    } else {
        $("import-result").classList.add("hidden");
        showMessage("import-message", result.data.message || "The import failed.", "error");
    }
}

async function uploadCsv(event) {
    event.preventDefault();
    const fileInput = $("csv-file");
    if (!fileInput.files.length) {
        showMessage("import-message", "Please choose a CSV file first.", "error");
        return;
    }
    const formData = new FormData();
    formData.append("file", fileInput.files[0]);

    const button = $("upload-btn");
    setBusy(button, true, "Uploading...");
    showMessage("import-message", "", "info");
    const result = await api("/api/upload", { method: "POST", body: formData });
    setBusy(button, false);
    handleImportResponse(result);
}

async function loadDataFiles() {
    const select = $("data-file-select");
    const result = await api("/api/data-files");
    select.textContent = "";
    const files = result.ok ? result.data.files : [];
    if (!files.length) {
        const option = document.createElement("option");
        option.value = "";
        option.textContent = "(no CSV files in the data folder)";
        select.appendChild(option);
        $("data-import-btn").disabled = true;
        return;
    }
    files.forEach((name) => {
        const option = document.createElement("option");
        option.value = name;
        option.textContent = name;
        select.appendChild(option);
    });
    $("data-import-btn").disabled = false;
}

async function importDataFile(event) {
    event.preventDefault();
    const filename = $("data-file-select").value;
    if (!filename) {
        showMessage("import-message", "There is no CSV file in the data folder to import.", "error");
        return;
    }
    const button = $("data-import-btn");
    setBusy(button, true, "Importing...");
    showMessage("import-message", "", "info");
    const result = await api("/api/import-data-file", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ filename: filename }),
    });
    setBusy(button, false);
    handleImportResponse(result);
}

// ---------------------------------------------------------------------------
// Add book
// ---------------------------------------------------------------------------
async function addBook(event) {
    event.preventDefault();
    const form = $("add-book-form");
    const payload = {
        title: form.title.value,
        author: form.author.value,
        genre: form.genre.value,
        publisher: form.publisher.value,
        isbn: form.isbn.value,
        year: form.year.value,
    };

    const button = $("add-book-btn");
    setBusy(button, true, "Adding...");
    const result = await api("/api/books", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
    });
    setBusy(button, false);

    if (result.ok) {
        showMessage("add-book-message", result.data.message, "success");
        form.reset();
        refreshEverything();
    } else {
        const type = result.status === 409 ? "info" : "error";
        showMessage("add-book-message", result.data.message || "The book could not be added.", type);
    }
}

// ---------------------------------------------------------------------------
// Search
// ---------------------------------------------------------------------------
const SEARCH_TYPES = {
    author: { placeholder: "e.g. George Orwell", path: "/api/books/author/" },
    genre: { placeholder: "e.g. Science Fiction", path: "/api/books/genre/" },
    publisher: { placeholder: "e.g. Penguin", path: "/api/books/publisher/" },
    isbn: { placeholder: "e.g. 9780451524935", path: "/api/books/isbn/" },
};
let currentSearch = "author";

function selectSearchTab(type) {
    currentSearch = type;
    document.querySelectorAll(".tab").forEach((tab) => {
        tab.classList.toggle("active", tab.dataset.search === type);
    });
    $("search-input").placeholder = SEARCH_TYPES[type].placeholder;
    $("search-input").value = "";
    $("search-input").focus();
    $("search-results-wrap").classList.add("hidden");
    showMessage("search-message", "", "info");
}

async function runSearch(event) {
    event.preventDefault();
    const value = $("search-input").value.trim();
    if (!value) {
        showMessage("search-message", "Please type something to search for.", "error");
        $("search-results-wrap").classList.add("hidden");
        return;
    }

    const button = $("search-btn");
    setBusy(button, true, "Searching...");
    const result = await api(SEARCH_TYPES[currentSearch].path + encodeURIComponent(value));
    setBusy(button, false);

    if (!result.ok && result.status !== 404) {
        showMessage("search-message", result.data.message || "The search failed.", "error");
        $("search-results-wrap").classList.add("hidden");
        return;
    }

    const books = result.data.books || [];
    if (!books.length) {
        showMessage("search-message", result.data.message || "No books found.", "info");
        $("search-results-wrap").classList.add("hidden");
        return;
    }

    showMessage("search-message", "", "info");
    $("search-count").textContent = books.length + (books.length === 1 ? " book found." : " books found.");
    renderBooksTable($("search-results"), books);
    $("search-results-wrap").classList.remove("hidden");
}

// ---------------------------------------------------------------------------
// Browse all books
// ---------------------------------------------------------------------------
async function loadBooks() {
    const result = await api("/api/books");
    if (!result.ok) {
        showMessage("browse-message", result.data.message || "Could not load the books.", "error");
        $("browse-count").textContent = "";
        renderBooksTable($("browse-results"), []);
        return;
    }
    showMessage("browse-message", result.data.message, "info");
    $("browse-count").textContent = result.data.count + (result.data.count === 1 ? " book in the library." : " books in the library.");
    renderBooksTable($("browse-results"), result.data.books);
}

// ---------------------------------------------------------------------------
// Graph visualization (own small SVG renderer - no external library needed)
// ---------------------------------------------------------------------------
const NODE_STYLE = {
    Author: { color: "#2a9d8f", radius: 9 },
    Book: { color: "#1d4e89", radius: 8 },
    Genre: { color: "#e9a23b", radius: 11 },
    Publisher: { color: "#9b5de5", radius: 11 },
};
const SVG_NS = "http://www.w3.org/2000/svg";
const GRAPH_WIDTH = 1000;

function shortLabel(text) {
    return text.length > 24 ? text.slice(0, 22) + "..." : text;
}

// Force-directed layout: nodes repel each other, edges act like springs, and each
// node type is gently pulled towards its own column (Author | Book | Genre/Publisher).
function layoutGraph(nodes, edges, width, height) {
    const columns = { Author: 0.12, Book: 0.45, Genre: 0.82, Publisher: 0.92 };
    const seen = {};
    const totals = {};
    nodes.forEach((n) => { totals[n.type] = (totals[n.type] || 0) + 1; });
    nodes.forEach((n) => {
        seen[n.type] = (seen[n.type] || 0) + 1;
        n.x = width * columns[n.type] + (Math.random() - 0.5) * 30;
        n.y = (height * seen[n.type]) / (totals[n.type] + 1);
        n.vx = 0;
        n.vy = 0;
    });
    const index = new Map(nodes.map((n) => [n.id, n]));
    const links = edges.map((e) => ({ a: index.get(e.from), b: index.get(e.to) })).filter((l) => l.a && l.b);

    for (let step = 0; step < 280; step++) {
        const cooling = 1 - step / 280;
        for (let i = 0; i < nodes.length; i++) {
            for (let j = i + 1; j < nodes.length; j++) {
                const a = nodes[i], b = nodes[j];
                let dx = a.x - b.x, dy = a.y - b.y;
                let dist2 = dx * dx + dy * dy;
                if (dist2 < 0.01) { dx = Math.random() - 0.5; dy = Math.random() - 0.5; dist2 = 1; }
                if (dist2 > 40000) continue;
                const force = 2600 / dist2;
                const dist = Math.sqrt(dist2);
                a.vx += (dx / dist) * force; a.vy += (dy / dist) * force;
                b.vx -= (dx / dist) * force; b.vy -= (dy / dist) * force;
            }
        }
        links.forEach((l) => {
            const dx = l.b.x - l.a.x, dy = l.b.y - l.a.y;
            const dist = Math.sqrt(dx * dx + dy * dy) || 1;
            const force = (dist - 110) * 0.02;
            l.a.vx += (dx / dist) * force; l.a.vy += (dy / dist) * force;
            l.b.vx -= (dx / dist) * force; l.b.vy -= (dy / dist) * force;
        });
        nodes.forEach((n) => {
            n.vx += (width * columns[n.type] - n.x) * 0.012;
            n.vy += (height / 2 - n.y) * 0.004;
            n.x += Math.max(-12, Math.min(12, n.vx)) * cooling;
            n.y += Math.max(-12, Math.min(12, n.vy)) * cooling;
            n.vx *= 0.6;
            n.vy *= 0.6;
            n.x = Math.max(30, Math.min(width - 30, n.x));
            n.y = Math.max(20, Math.min(height - 20, n.y));
        });
    }
    return links;
}

function svgElement(name, attributes) {
    const element = document.createElementNS(SVG_NS, name);
    Object.keys(attributes || {}).forEach((key) => element.setAttribute(key, attributes[key]));
    return element;
}

function drawGraph(data) {
    const container = $("graph-container");
    container.textContent = "";
    const nodes = data.nodes.map((n) => Object.assign({}, n));
    if (!nodes.length) {
        return;
    }
    const height = Math.max(420, Math.min(1100, nodes.length * 9));
    const links = layoutGraph(nodes, data.edges, GRAPH_WIDTH, height);

    const svg = svgElement("svg", { viewBox: "0 0 " + GRAPH_WIDTH + " " + height });
    const defs = svgElement("defs");
    const marker = svgElement("marker", { id: "arrow", viewBox: "0 0 10 10", refX: "17", refY: "5", markerWidth: "6", markerHeight: "6", orient: "auto-start-reverse" });
    marker.appendChild(svgElement("path", { d: "M 0 0 L 10 5 L 0 10 z", fill: "#9aa9bd" }));
    defs.appendChild(marker);
    svg.appendChild(defs);

    const edgeLayer = svgElement("g");
    const nodeLayer = svgElement("g");
    svg.appendChild(edgeLayer);
    svg.appendChild(nodeLayer);

    const lineElements = links.map((link, i) => {
        const line = svgElement("line", { class: "edge", "marker-end": "url(#arrow)" });
        const title = svgElement("title");
        title.textContent = link.a.label + "  -[" + data.edges[i].label + "]->  " + link.b.label;
        line.appendChild(title);
        edgeLayer.appendChild(line);
        return { line: line, link: link };
    });

    const groups = new Map();
    nodes.forEach((node) => {
        const style = NODE_STYLE[node.type];
        const group = svgElement("g");
        const circle = svgElement("circle", { class: "node", r: style.radius, fill: style.color });
        const title = svgElement("title");
        title.textContent = node.type + ": " + node.label;
        circle.appendChild(title);
        const text = svgElement("text", { dx: style.radius + 4, dy: 4 });
        text.textContent = shortLabel(node.label);
        group.appendChild(circle);
        group.appendChild(text);
        nodeLayer.appendChild(group);
        groups.set(node.id, group);
        enableDrag(svg, circle, node, update);
        circle.addEventListener("click", () => highlight(node.id));
    });

    function update() {
        lineElements.forEach((item) => {
            item.line.setAttribute("x1", item.link.a.x);
            item.line.setAttribute("y1", item.link.a.y);
            item.line.setAttribute("x2", item.link.b.x);
            item.line.setAttribute("y2", item.link.b.y);
        });
        nodes.forEach((node) => {
            groups.get(node.id).setAttribute("transform", "translate(" + node.x + "," + node.y + ")");
        });
    }

    let selected = null;
    function highlight(nodeId) {
        selected = selected === nodeId ? null : nodeId;
        const near = new Set([selected]);
        links.forEach((l) => {
            if (l.a.id === selected) near.add(l.b.id);
            if (l.b.id === selected) near.add(l.a.id);
        });
        groups.forEach((group, id) => group.classList.toggle("dim", selected !== null && !near.has(id)));
        lineElements.forEach((item) => {
            const linked = item.link.a.id === selected || item.link.b.id === selected;
            item.line.classList.toggle("dim", selected !== null && !linked);
        });
    }

    update();
    container.appendChild(svg);
}

function enableDrag(svg, circle, node, onMove) {
    let dragging = false;
    function toSvgPoint(event) {
        const point = svg.createSVGPoint();
        point.x = event.clientX;
        point.y = event.clientY;
        return point.matrixTransform(svg.getScreenCTM().inverse());
    }
    circle.addEventListener("pointerdown", (event) => {
        dragging = true;
        circle.setPointerCapture(event.pointerId);
        event.preventDefault();
    });
    circle.addEventListener("pointermove", (event) => {
        if (!dragging) return;
        const point = toSvgPoint(event);
        node.x = point.x;
        node.y = point.y;
        onMove();
    });
    const stop = (event) => {
        dragging = false;
        if (circle.hasPointerCapture(event.pointerId)) circle.releasePointerCapture(event.pointerId);
    };
    circle.addEventListener("pointerup", stop);
    circle.addEventListener("pointercancel", stop);
}

async function loadGraph() {
    const limit = $("graph-limit").value;
    const result = await api("/api/graph?limit=" + encodeURIComponent(limit));
    if (!result.ok) {
        showMessage("graph-message", result.data.message || "Could not load the graph.", "error");
        $("graph-container").textContent = "";
        return;
    }
    showMessage("graph-message", result.data.message, "info");
    drawGraph(result.data);
}

// ---------------------------------------------------------------------------
// Start-up
// ---------------------------------------------------------------------------
document.addEventListener("DOMContentLoaded", async () => {
    $("upload-form").addEventListener("submit", uploadCsv);
    $("data-folder-form").addEventListener("submit", importDataFile);
    $("add-book-form").addEventListener("submit", addBook);
    $("search-form").addEventListener("submit", runSearch);
    $("refresh-stats-btn").addEventListener("click", loadStatistics);
    $("refresh-books-btn").addEventListener("click", loadBooks);
    $("refresh-graph-btn").addEventListener("click", loadGraph);
    $("graph-limit").addEventListener("change", loadGraph);
    document.querySelectorAll(".tab").forEach((tab) => {
        tab.addEventListener("click", () => selectSearchTab(tab.dataset.search));
    });

    loadDataFiles();
    const connected = await checkConnection();
    if (connected) {
        refreshEverything();
    } else {
        renderBooksTable($("browse-results"), []);
    }
});
