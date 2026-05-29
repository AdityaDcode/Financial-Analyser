from flask import (
    Blueprint,
    request,
    jsonify,
)

from config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
)

from services.rag_service import (
    RAGService,
)

from services.chatbot_service import (
    ChatbotService,
)


rag_bp = Blueprint(
    "rag",
    __name__,
)


# ============================================================
# SERVICES
# ============================================================

rag_service = RAGService()

chatbot_service = ChatbotService(
    api_key=GEMINI_API_KEY,
    model_name=GEMINI_MODEL,
)


# ============================================================
# CHAT WITH ANNUAL REPORT
# ============================================================

@rag_bp.route(
    "/chat",
    methods=["POST"],
)
def chat():

    try:

        data = request.get_json()

        # ----------------------------------------------------
        # VALIDATION
        # ----------------------------------------------------

        if not data:

            return jsonify(
                {
                    "available": False,
                    "error":
                        "Request body missing",
                }
            ), 400

        query = data.get("query")

        company_name = data.get(
            "company_name"
        )

        year = data.get("year")

        section = data.get("section")

        if not query:

            return jsonify(
                {
                    "available": False,
                    "error":
                        "query required",
                }
            ), 400

        # ----------------------------------------------------
        # RAG RETRIEVAL
        # ----------------------------------------------------

        rag_result = rag_service.query(
            user_query=query,

            company_name=company_name,

            year=year,

            section_filter=section,

            top_k=5,
        )

        # ----------------------------------------------------
        # CHATBOT RESPONSE
        # ----------------------------------------------------

        chatbot_response = (
            chatbot_service.generate_response(
                query=query,

                context=
                    rag_result["context"],
            )
        )

        # ----------------------------------------------------
        # FINAL RESPONSE
        # ----------------------------------------------------

        return jsonify(
            {
                "available": True,

                "query": query,

                "answer":
                    chatbot_response,

                "sources":
                    rag_result["sources"],

                "detected_section":
                    rag_result[
                        "detected_section"
                    ],

                "total_results":
                    rag_result[
                        "total_results"
                    ],
            }
        )

    except Exception as e:

        return jsonify(
            {
                "available": False,
                "error": str(e),
            }
        ), 500


# ============================================================
# SEARCH CONTEXT ONLY
# ============================================================

@rag_bp.route(
    "/search-context",
    methods=["POST"],
)
def search_context():

    try:

        data = request.get_json()

        if not data:

            return jsonify(
                {
                    "available": False,
                    "error":
                        "Request body missing",
                }
            ), 400

        query = data.get("query")

        company_name = data.get(
            "company_name"
        )

        year = data.get("year")

        section = data.get("section")

        if not query:

            return jsonify(
                {
                    "available": False,
                    "error":
                        "query required",
                }
            ), 400

        # ----------------------------------------------------
        # SEARCH ONLY
        # ----------------------------------------------------

        rag_result = rag_service.query(
            user_query=query,

            company_name=company_name,

            year=year,

            section_filter=section,

            top_k=5,
        )

        return jsonify(
            {
                "available": True,

                "query": query,

                "context":
                    rag_result["context"],

                "sources":
                    rag_result["sources"],

                "detected_section":
                    rag_result[
                        "detected_section"
                    ],

                "retrieved_chunks":
                    rag_result[
                        "retrieved_chunks"
                    ],
            }
        )

    except Exception as e:

        return jsonify(
            {
                "available": False,
                "error": str(e),
            }
        ), 500


# ============================================================
# GET AVAILABLE SECTIONS
# ============================================================

@rag_bp.route(
    "/rag-sections",
    methods=["GET"],
)
def get_rag_sections():

    sections = [
        "mdna",
        "financial_statements",
        "notes_to_accounts",
        "risk_factors",
        "corporate_governance",
        "shareholding_pattern",
        "related_party_transactions",
        "segment_reporting",
    ]

    return jsonify(
        {
            "available": True,
            "sections": sections,
        }
    )


# ============================================================
# HEALTH CHECK
# ============================================================

@rag_bp.route(
    "/rag-health",
    methods=["GET"],
)
def rag_health():

    try:

        stats = (
            rag_service
            .chroma_service
            .get_collection_stats()
        )

        return jsonify(
            {
                "available": True,

                "status": "healthy",

                "vector_database":
                    stats,
            }
        )

    except Exception as e:

        return jsonify(
            {
                "available": False,
                "status": "unhealthy",
                "error": str(e),
            }
        ), 500