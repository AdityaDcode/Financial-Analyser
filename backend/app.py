from flask import Flask
from flask_cors import CORS

# ============================================================
# ROUTES
# ============================================================

from routes.search_routes import (
    search_bp,
)

from routes.financial_routes import (
    financial_bp,
)

from routes.report_routes import (
    report_bp,
)

from routes.ai_routes import (
    ai_bp,
)

from routes.rag_routes import (
    rag_bp,
)


# ============================================================
# CREATE APP
# ============================================================

def create_app():

    app = Flask(__name__)

    # --------------------------------------------------------
    # CORS
    # --------------------------------------------------------

    CORS(
        app,
        resources={
            r"/api/*": {
                "origins": "*"
            }
        }
    )

    # --------------------------------------------------------
    # REGISTER BLUEPRINTS
    # --------------------------------------------------------

    app.register_blueprint(
        search_bp,
        url_prefix="/api",
    )

    app.register_blueprint(
        financial_bp,
        url_prefix="/api",
    )

    app.register_blueprint(
        report_bp,
        url_prefix="/api",
    )

    app.register_blueprint(
        ai_bp,
        url_prefix="/api",
    )

    app.register_blueprint(
        rag_bp,
        url_prefix="/api",
    )

    # --------------------------------------------------------
    # ROOT ROUTE
    # --------------------------------------------------------

    @app.route("/")

    def home():

        return {
            "available": True,

            "message":
                "AI Financial Analyzer API",

            "version": "1.0.0",

            "features": [
                "Annual Report Parsing",
                "Section Classification",
                "AI Financial Analysis",
                "Financial RAG Chatbot",
                "Chroma Vector Search",
            ],
        }

    # --------------------------------------------------------
    # API HEALTH CHECK
    # --------------------------------------------------------

    @app.route("/health")

    def health():

        return {
            "available": True,
            "status": "healthy",
        }

    return app


# ============================================================
# APP INSTANCE
# ============================================================

app = create_app()


# ============================================================
# RUN SERVER
# ============================================================

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True,
    )