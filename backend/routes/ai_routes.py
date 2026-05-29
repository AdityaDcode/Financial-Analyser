from pathlib import Path
import json

from flask import Blueprint, request, jsonify

from config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    PARSED_REPORTS_DIR,
)

from services.ai_analyzer import AIAnalyzer


ai_bp = Blueprint("ai", __name__)


# ============================================================
# AI ANALYZER INSTANCE
# ============================================================

ai_analyzer = AIAnalyzer(
    api_key=GEMINI_API_KEY,
    model_name=GEMINI_MODEL,
)


# ============================================================
# GET AVAILABLE SECTIONS
# ============================================================

@ai_bp.route(
    "/available-sections",
    methods=["GET"],
)
def get_available_sections():

    return jsonify(
        {
            "available": True,

            "sections":
                ai_analyzer
                .get_available_sections()
        }
    )


# ============================================================
# ANALYZE SELECTED SECTION
# ============================================================

@ai_bp.route(
    "/analyze-section",
    methods=["POST"],
)
def analyze_section():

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

        company_name = data.get(
            "company_name"
        )

        year = data.get("year")

        section = data.get("section")

        if not company_name:

            return jsonify(
                {
                    "available": False,
                    "error":
                        "company_name required",
                }
            ), 400

        if not year:

            return jsonify(
                {
                    "available": False,
                    "error":
                        "year required",
                }
            ), 400

        if not section:

            return jsonify(
                {
                    "available": False,
                    "error":
                        "section required",
                }
            ), 400

        # ----------------------------------------------------
        # FIND PARSED REPORT JSON
        # ----------------------------------------------------

        # Standardize company and year names
        import re
        safe_company = re.sub(r"[^a-zA-Z0-9_\-]", "_", company_name.strip())
        safe_company = re.sub(r"_+", "_", safe_company)
        file_name = f"{safe_company}_{year}_sections.json"

        parsed_report_path = (
            PARSED_REPORTS_DIR /
            file_name
        )

        if not parsed_report_path.exists():

            return jsonify(
                {
                    "available": False,

                    "error":
                        "Parsed report "
                        "not found",
                }
            ), 404

        # ----------------------------------------------------
        # LOAD JSON
        # ----------------------------------------------------

        with open(
            parsed_report_path,
            "r",
            encoding="utf-8",
        ) as file_obj:

            classified_data = json.load(
                file_obj
            )

        # ----------------------------------------------------
        # RUN AI ANALYSIS
        # ----------------------------------------------------

        result = (
            ai_analyzer.analyze_section(
                classified_data=
                    classified_data,

                section_name=
                    section,
            )
        )

        return jsonify(result)

    except Exception as e:

        return jsonify(
            {
                "available": False,
                "error": str(e),
            }
        ), 500