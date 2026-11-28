from flask import Flask


def register_routes(app: Flask):
    """Attach every blueprint to the Flask app."""
    from routes.books import books_bp
    from routes.search import search_bp
    from routes.statistics import statistics_bp
    from routes.upload import upload_bp

    app.register_blueprint(books_bp)
    app.register_blueprint(search_bp)
    app.register_blueprint(upload_bp)
    app.register_blueprint(statistics_bp)
