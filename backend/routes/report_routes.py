from flask import (
    Blueprint,
    request,
    jsonify,
)

import json
import logging

from pathlib import Path

from config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
)

from services.ai_analyzer import (
    AIAnalyzer,
)


# =========================================================
# LOGGER
# =========================================================

logger = logging.getLogger(__name__)


# =========================================================
# BLUEPRINT
# =========================================================

report_bp = Blueprint(
    "report_bp",
    __name__,
)


# =========================================================
# INITIALIZE AI ANALYZER
# =========================================================

analyzer = AIAnalyzer(
    api_key=GEMINI_API_KEY,
    model_name=GEMINI_MODEL,
)


# =========================================================
# HEALTH CHECK
# =========================================================

@report_bp.route(
    "/health",
    methods=["GET"],
)
def health_check():

    return jsonify({
        "success": True,
        "message":
            "Report routes working",
    })


# =========================================================
# GET AVAILABLE SECTIONS
# =========================================================

@report_bp.route(
    "/available-sections",
    methods=["GET"],
)
def get_available_sections():

    try:

        sections = (
            analyzer.get_available_sections()
        )

        return jsonify({
            "success": True,
            "sections": sections,
        })

    except Exception as e:

        logger.exception(
            "Failed fetching sections"
        )

        return jsonify({
            "success": False,
            "error": str(e),
        }), 500


# =========================================================
# ANALYZE SINGLE SECTION
# =========================================================

@report_bp.route(
    "/analyze-section",
    methods=["POST"],
)
def analyze_section():

    try:

        data = request.get_json()

        if not data:

            return jsonify({
                "success": False,
                "error":
                    "No JSON body provided",
            }), 400

        classified_file = data.get(
            "classified_file"
        )

        section_name = data.get(
            "section_name"
        ) or data.get("section")

        # Fallback to resolve standard file names from company_name and year parameters
        company_name = data.get("company_name")
        year = data.get("year")
        if not classified_file and company_name and year:
            import re
            safe_company = re.sub(r"[^a-zA-Z0-9_\-]", "_", str(company_name).strip())
            safe_company = re.sub(r"_+", "_", safe_company)
            classified_file = f"data/parsed_reports/{safe_company}_{year}_sections.json"

        save_output = data.get(
            "save_output",
            True,
        )

        # -------------------------------------------------
        # VALIDATION
        # -------------------------------------------------

        if not classified_file:

            return jsonify({
                "success": False,
                "error":
                    "classified_file (or company_name & year) is required",
            }), 400

        if not section_name:

            return jsonify({
                "success": False,
                "error":
                    "section_name (or section) is required",
            }), 400

        # -------------------------------------------------
        # FILE CHECK
        # -------------------------------------------------

        classified_path = Path(
            classified_file
        )

        if not classified_path.exists():

            return jsonify({
                "success": False,
                "error":
                    "Classified JSON file not found",
            }), 404

        # -------------------------------------------------
        # LOAD JSON
        # -------------------------------------------------

        with open(
            classified_path,
            "r",
            encoding="utf-8",
        ) as file_obj:

            classified_data = json.load(
                file_obj
            )

        logger.info(
            f"Analyzing section: "
            f"{section_name}"
        )

        # -------------------------------------------------
        # AI ANALYSIS
        # -------------------------------------------------

        result = analyzer.analyze_section(
            classified_data=
                classified_data,

            section_name=
                section_name,

            save_output=
                save_output,
        )

        return jsonify({
            "success": True,
            "result": result,
        })

    except Exception as e:

        logger.exception(
            "Section analysis failed"
        )

        return jsonify({
            "success": False,
            "error": str(e),
        }), 500


# =========================================================
# ANALYZE MULTIPLE SECTIONS
# =========================================================

@report_bp.route(
    "/analyze-multiple",
    methods=["POST"],
)
def analyze_multiple_sections():

    try:

        data = request.get_json()

        if not data:

            return jsonify({
                "success": False,
                "error":
                    "No JSON body provided",
            }), 400

        classified_file = data.get(
            "classified_file"
        )

        sections = data.get(
            "sections",
            [],
        )

        save_output = data.get(
            "save_output",
            True,
        )

        # -------------------------------------------------
        # VALIDATION
        # -------------------------------------------------

        if not classified_file:

            return jsonify({
                "success": False,
                "error":
                    "classified_file is required",
            }), 400

        if not sections:

            return jsonify({
                "success": False,
                "error":
                    "sections list is required",
            }), 400

        # -------------------------------------------------
        # FILE CHECK
        # -------------------------------------------------

        classified_path = Path(
            classified_file
        )

        if not classified_path.exists():

            return jsonify({
                "success": False,
                "error":
                    "Classified file not found",
            }), 404

        # -------------------------------------------------
        # LOAD JSON
        # -------------------------------------------------

        with open(
            classified_path,
            "r",
            encoding="utf-8",
        ) as file_obj:

            classified_data = json.load(
                file_obj
            )

        # -------------------------------------------------
        # ANALYZE ALL SECTIONS
        # -------------------------------------------------

        results = {}

        for section_name in sections:

            try:

                logger.info(
                    f"Analyzing: "
                    f"{section_name}"
                )

                result = (
                    analyzer.analyze_section(
                        classified_data=
                            classified_data,

                        section_name=
                            section_name,

                        save_output=
                            save_output,
                    )
                )

                results[
                    section_name
                ] = result

            except Exception as section_error:

                logger.exception(
                    f"Failed section: "
                    f"{section_name}"
                )

                results[
                    section_name
                ] = {
                    "available": False,
                    "error":
                        str(section_error),
                }

        return jsonify({
            "success": True,
            "results": results,
        })

    except Exception as e:

        logger.exception(
            "Multi-section analysis failed"
        )

        return jsonify({
            "success": False,
            "error": str(e),
        }), 500


# =========================================================
# ANALYZE ALL AVAILABLE SECTIONS
# =========================================================

@report_bp.route(
    "/analyze-all",
    methods=["POST"],
)
def analyze_all_sections():

    try:

        data = request.get_json()

        if not data:

            return jsonify({
                "success": False,
                "error":
                    "No JSON body provided",
            }), 400

        classified_file = data.get(
            "classified_file"
        )

        save_output = data.get(
            "save_output",
            True,
        )

        # -------------------------------------------------
        # VALIDATION
        # -------------------------------------------------

        if not classified_file:

            return jsonify({
                "success": False,
                "error":
                    "classified_file is required",
            }), 400

        classified_path = Path(
            classified_file
        )

        if not classified_path.exists():

            return jsonify({
                "success": False,
                "error":
                    "Classified file not found",
            }), 404

        # -------------------------------------------------
        # LOAD JSON
        # -------------------------------------------------

        with open(
            classified_path,
            "r",
            encoding="utf-8",
        ) as file_obj:

            classified_data = json.load(
                file_obj
            )

        # -------------------------------------------------
        # ANALYZE ALL
        # -------------------------------------------------

        results = {}

        for section_name in (
            analyzer.AVAILABLE_SECTIONS
        ):

            try:

                logger.info(
                    f"Analyzing section: "
                    f"{section_name}"
                )

                result = (
                    analyzer.analyze_section(
                        classified_data=
                            classified_data,

                        section_name=
                            section_name,

                        save_output=
                            save_output,
                    )
                )

                results[
                    section_name
                ] = result

            except Exception as section_error:

                logger.exception(
                    f"Failed: "
                    f"{section_name}"
                )

                results[
                    section_name
                ] = {
                    "available": False,
                    "error":
                        str(section_error),
                }

        return jsonify({
            "success": True,
            "results": results,
        })

    except Exception as e:

        logger.exception(
            "Analyze all failed"
        )

        return jsonify({
            "success": False,
            "error": str(e),
        }), 500