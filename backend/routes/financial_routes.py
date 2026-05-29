from pathlib import Path
import json

from flask import (
    Blueprint,
    request,
    jsonify,
)

from services.pdf_parser import (
    PDFParser,
)

from services.section_classifier import (
    SectionClassifier,
)

from services.embedding_service import (
    EmbeddingService,
)

from services.chroma_service import (
    ChromaService,
)

from services.stock_service import (
    NSEStockFetcher,
)


financial_bp = Blueprint(
    "financial",
    __name__,
)


# ============================================================
# SERVICES
# ============================================================

pdf_parser = PDFParser()

section_classifier = (
    SectionClassifier()
)

embedding_service = (
    EmbeddingService()
)

chroma_service = (
    ChromaService()
)

stock_fetcher = (
    NSEStockFetcher()
)


# ============================================================
# PATHS
# ============================================================

UPLOADS_DIR = Path(
    "uploads"
)

PARSED_REPORTS_DIR = Path(
    "data/parsed_reports"
)

UPLOADS_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

PARSED_REPORTS_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


# ============================================================
# PROCESS ANNUAL REPORT
# ============================================================

@financial_bp.route(
    "/process-report",
    methods=["POST"],
)
def process_report():

    try:

        # ----------------------------------------------------
        # VALIDATE FILE
        # ----------------------------------------------------

        if "file" not in request.files:

            return jsonify(
                {
                    "available": False,
                    "error":
                        "PDF file missing",
                }
            ), 400

        file = request.files["file"]

        company_name = request.form.get(
            "company_name"
        )

        year = request.form.get("year")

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

        if file.filename == "":

            return jsonify(
                {
                    "available": False,
                    "error":
                        "Invalid file",
                }
            ), 400

        # ----------------------------------------------------
        # SAVE PDF WITH NORMALIZED NAME
        # ----------------------------------------------------

        import re
        safe_company = re.sub(r"[^a-zA-Z0-9_\-]", "_", company_name.strip())
        safe_company = re.sub(r"_+", "_", safe_company)
        standard_filename = f"{safe_company}_{year}.pdf"

        pdf_path = (
            UPLOADS_DIR /
            standard_filename
        )

        file.save(pdf_path)


        # ----------------------------------------------------
        # STEP 1 -> PDF PARSING
        # ----------------------------------------------------

        parsed_data = (
            pdf_parser
            .parse_annual_report(
                pdf_path=str(pdf_path),

                company_name=
                    safe_company,

                year=int(year),

                save_output=True,
            )
        )

        # ----------------------------------------------------
        # STEP 2 -> SECTION CLASSIFICATION
        # ----------------------------------------------------

        classified_data = (
            section_classifier
            .classify_sections(
                parsed_pdf_data=
                    parsed_data,

                save_output=True,
            )
        )

        # ----------------------------------------------------
        # STEP 3 -> EMBEDDINGS
        # ----------------------------------------------------

        embedding_data = (
            embedding_service
            .process_document(
                classified_data=
                    classified_data,

                save_output=True,
            )
        )

        # ----------------------------------------------------
        # STEP 4 -> CHROMADB STORAGE
        # ----------------------------------------------------

        chroma_documents = (
            embedding_service
            .prepare_chroma_documents(
                embedding_data
            )
        )

        chroma_result = (
            chroma_service
            .store_embeddings(
                chroma_documents
            )
        )

        # ----------------------------------------------------
        # FINAL RESPONSE
        # ----------------------------------------------------

        return jsonify(
            {
                "available": True,

                "message":
                    "Annual report "
                    "processed successfully",

                "company_name":
                    company_name,

                "year":
                    year,

                "total_pages":
                    parsed_data[
                        "total_pages"
                    ],

                "total_chunks":
                    embedding_data[
                        "total_chunks"
                    ],

                "vector_storage":
                    chroma_result,

                "available_sections":
                    list(
                        classified_data[
                            "sections"
                        ].keys()
                    ),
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
# DISCOVER AND PROCESS REPORT
# ============================================================

@financial_bp.route(
    "/discover-and-process",
    methods=["POST"],
)
def discover_and_process():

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

        company_name = data.get("company_name")

        year = data.get("year")

        if not company_name:

            return jsonify(
                {
                    "available": False,
                    "error":
                        "company_name required",
                }
            ), 400

        # Step 1: Discover & download PDF
        try:

            report_info = (
                stock_fetcher
                .get_recent_annual_report(
                    company_name=
                        company_name,
                    download=True,
                )
            )

        except Exception as e:

            return jsonify(
                {
                    "available": False,
                    "error":
                        f"Discovery failed: {str(e)}",
                }
            ), 404

        if (
            not report_info.get("downloaded")
            or not report_info.get("local_path")
        ):

            return jsonify(
                {
                    "available": False,
                    "error":
                        "Report not downloaded",
                }
            ), 500

        pdf_path = Path(
            report_info["local_path"]
        )

        detected_company = (
            report_info.get(
                "matched_company"
            ) or company_name
        )

        detected_year = (
            report_info.get(
                "report_year"
            ) or year or 2024
        )

        try:

            detected_year = int(
                detected_year
            )

        except Exception:

            detected_year = (
                int(year)
                if year else 2024
            )

        # Rename downloaded PDF to standard safe name format
        import re
        safe_company = re.sub(r"[^a-zA-Z0-9_\-]", "_", str(detected_company).strip())
        safe_company = re.sub(r"_+", "_", safe_company)
        standard_filename = f"{safe_company}_{detected_year}.pdf"
        standard_pdf_path = pdf_path.parent / standard_filename

        try:
            if pdf_path.exists() and pdf_path != standard_pdf_path:
                pdf_path.rename(standard_pdf_path)
                pdf_path = standard_pdf_path
        except Exception as rename_err:
            logger.warning(f"Could not rename downloaded report: {rename_err}")

        # Step 2: PDF Parsing
        parsed_data = (
            pdf_parser
            .parse_annual_report(
                pdf_path=str(pdf_path),
                company_name=safe_company,
                year=detected_year,
                save_output=True,
            )
        )

        # Step 3: Section Classification
        classified_data = (
            section_classifier
            .classify_sections(
                parsed_pdf_data=parsed_data,
                save_output=True,
            )
        )

        # Step 4: Embeddings
        embedding_data = (
            embedding_service
            .process_document(
                classified_data=
                    classified_data,
                save_output=True,
            )
        )

        # Step 5: Store in ChromaDB
        chroma_documents = (
            embedding_service
            .prepare_chroma_documents(
                embedding_data
            )
        )

        chroma_result = (
            chroma_service
            .store_embeddings(
                chroma_documents
            )
        )

        return jsonify(
            {
                "available": True,
                "message":
                    "Report auto-discovered "
                    "and processed successfully",
                "company_name":
                    detected_company,
                "year":
                    detected_year,
                "total_pages":
                    parsed_data[
                        "total_pages"
                    ],
                "total_chunks":
                    embedding_data[
                        "total_chunks"
                    ],
                "vector_storage":
                    chroma_result,
                "report_title":
                    report_info.get(
                        "report_title"
                    ),
                "report_url":
                    report_info.get(
                        "report_url"
                    ),
                "available_sections":
                    list(
                        classified_data[
                            "sections"
                        ].keys()
                    ),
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
# GET REPORT SECTIONS
# ============================================================

@financial_bp.route(
    "/report-sections",
    methods=["GET"],
)
def get_report_sections():

    try:

        company_name = request.args.get(
            "company_name"
        )

        year = request.args.get("year")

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

        # Standardize company and year names
        import re
        safe_company = re.sub(r"[^a-zA-Z0-9_\-]", "_", company_name.strip())
        safe_company = re.sub(r"_+", "_", safe_company)
        file_name = f"{safe_company}_{year}_sections.json"

        file_path = (
            PARSED_REPORTS_DIR /
            file_name
        )

        if not file_path.exists():

            return jsonify(
                {
                    "available": False,
                    "error":
                        "Processed report "
                        "not found",
                }
            ), 404

        with open(
            file_path,
            "r",
            encoding="utf-8",
        ) as file_obj:

            classified_data = json.load(
                file_obj
            )

        sections = (
            classified_data.get(
                "sections",
                {},
            )
        )

        response_sections = []

        for (
            section_name,
            section_data,
        ) in sections.items():

            response_sections.append(
                {
                    "section":
                        section_name,

                    "pages":
                        section_data.get(
                            "pages",
                            [],
                        ),

                    "available":
                        len(
                            section_data.get(
                                "pages",
                                [],
                            )
                        ) > 0,
                }
            )

        return jsonify(
            {
                "available": True,

                "company_name":
                    company_name,

                "year":
                    year,

                "sections":
                    response_sections,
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
# GET VECTOR DATABASE STATS
# ============================================================

@financial_bp.route(
    "/vector-stats",
    methods=["GET"],
)
def get_vector_stats():

    try:

        stats = (
            chroma_service
            .get_collection_stats()
        )

        return jsonify(
            {
                "available": True,
                "stats": stats,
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
# DELETE COMPANY DATA
# ============================================================

@financial_bp.route(
    "/delete-company-data",
    methods=["DELETE"],
)
def delete_company_data():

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

        company_name = data.get(
            "company_name"
        )

        year = data.get("year")

        if not company_name:

            return jsonify(
                {
                    "available": False,
                    "error":
                        "company_name required",
                }
            ), 400

        result = (
            chroma_service
            .delete_company_data(
                company_name=
                    company_name,

                year=year,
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


# ============================================================
# HEALTH CHECK
# ============================================================

@financial_bp.route(
    "/financial-health",
    methods=["GET"],
)
def financial_health():

    return jsonify(
        {
            "available": True,
            "status": "healthy",
            "services": {
                "pdf_parser": True,
                "section_classifier": True,
                "embedding_service": True,
                "chroma_service": True,
            },
        }
    )