import logging
import re
from pathlib import Path
from typing import Dict, List, Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from config import (
    BASE_HEADERS,
    ANNUAL_REPORTS_DIR,
)


logger = logging.getLogger(__name__)


class ReportService:
    """
    Production-grade Annual Report Service

    Features:
    - Investor relation crawling
    - Annual report discovery
    - PDF downloading
    - Report scoring
    - Smart report filtering
    """

    REPORT_KEYWORDS = [
        "annual report",
        "integrated report",
        "annual-report",
        "annual_report",
        "financial report",
        "investor report",
    ]

    PDF_PATTERNS = [
        r".*annual.*report.*\.pdf",
        r".*integrated.*report.*\.pdf",
        r".*financial.*report.*\.pdf",
    ]

    def __init__(self) -> None:

        self.session = requests.Session()

        self.session.headers.update(
            BASE_HEADERS
        )

        ANNUAL_REPORTS_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

    # =========================================================
    # MAIN REPORT SEARCH
    # =========================================================

    def find_annual_report(
        self,
        company_name: str,
        investor_relation_url: str,
    ) -> Dict[str, Any]:

        logger.info(
            f"Searching annual reports for "
            f"{company_name}"
        )

        try:

            response = self.session.get(
                investor_relation_url,
                timeout=20,
            )

            response.raise_for_status()

            soup = BeautifulSoup(
                response.text,
                "lxml",
            )

            report_candidates = (
                self.extract_report_links(
                    soup=soup,
                    base_url=
                        investor_relation_url,
                )
            )

            if not report_candidates:

                return {
                    "available": False,
                    "message":
                        "No annual reports found",
                }

            best_report = (
                self.select_best_report(
                    report_candidates
                )
            )

            return {
                "available": True,
                "company_name":
                    company_name,
                "report":
                    best_report,
                "total_candidates":
                    len(report_candidates),
            }

        except Exception as e:

            logger.exception(
                "Annual report search failed"
            )

            return {
                "available": False,
                "error": str(e),
            }

    # =========================================================
    # EXTRACT REPORT LINKS
    # =========================================================

    def extract_report_links(
        self,
        soup: BeautifulSoup,
        base_url: str,
    ) -> List[Dict[str, Any]]:

        report_links = []

        anchors = soup.find_all("a")

        for anchor in anchors:

            href = anchor.get("href")

            text = anchor.get_text(
                strip=True
            )

            if not href:
                continue

            full_url = urljoin(
                base_url,
                href,
            )

            combined_text = (
                f"{text} {href}"
            ).lower()

            if self.is_annual_report(
                combined_text
            ):

                report_links.append(
                    {
                        "title": text,
                        "url": full_url,
                        "score":
                            self.score_report(
                                combined_text
                            ),
                    }
                )

        return report_links

    # =========================================================
    # CHECK IF ANNUAL REPORT
    # =========================================================

    def is_annual_report(
        self,
        text: str,
    ) -> bool:

        text = text.lower()

        for keyword in (
            self.REPORT_KEYWORDS
        ):

            if keyword in text:
                return True

        for pattern in (
            self.PDF_PATTERNS
        ):

            if re.match(
                pattern,
                text,
            ):

                return True

        return False

    # =========================================================
    # REPORT SCORING
    # =========================================================

    def score_report(
        self,
        text: str,
    ) -> int:

        score = 0

        text = text.lower()

        if "annual report" in text:
            score += 50

        if "integrated report" in text:
            score += 40

        if ".pdf" in text:
            score += 20

        year_match = re.search(
            r"20\d{2}",
            text,
        )

        if year_match:
            score += 30

        return score

    # =========================================================
    # SELECT BEST REPORT
    # =========================================================

    def select_best_report(
        self,
        reports: List[Dict[str, Any]],
    ) -> Dict[str, Any]:

        reports.sort(
            key=lambda x: x["score"],
            reverse=True,
        )

        return reports[0]

    # =========================================================
    # DOWNLOAD REPORT
    # =========================================================

    def download_report(
        self,
        pdf_url: str,
        company_name: str,
        year: int,
    ) -> Dict[str, Any]:

        logger.info(
            f"Downloading annual report: "
            f"{company_name}"
        )

        try:

            response = self.session.get(
                pdf_url,
                timeout=60,
                stream=True,
            )

            response.raise_for_status()

            file_name = (
                f"{company_name}_{year}.pdf"
            )

            save_path = (
                ANNUAL_REPORTS_DIR /
                file_name
            )

            with open(
                save_path,
                "wb",
            ) as file_obj:

                for chunk in (
                    response.iter_content(
                        chunk_size=8192
                    )
                ):

                    if chunk:
                        file_obj.write(chunk)

            logger.info(
                f"Downloaded report: "
                f"{save_path}"
            )

            return {
                "available": True,
                "company_name":
                    company_name,
                "year": year,
                "pdf_url": pdf_url,
                "saved_path":
                    str(save_path),
            }

        except Exception as e:

            logger.exception(
                "Report download failed"
            )

            return {
                "available": False,
                "error": str(e),
            }

    # =========================================================
    # GET LOCAL REPORTS
    # =========================================================

    def get_local_reports(
        self,
    ) -> List[Dict[str, Any]]:

        reports = []

        pdf_files = (
            ANNUAL_REPORTS_DIR.glob(
                "*.pdf"
            )
        )

        for pdf_file in pdf_files:

            reports.append(
                {
                    "file_name":
                        pdf_file.name,
                    "path":
                        str(pdf_file.resolve()),
                    "size_mb":
                        round(
                            pdf_file.stat().st_size
                            / (1024 * 1024),
                            2,
                        ),
                }
            )

        return reports

    # =========================================================
    # DELETE REPORT
    # =========================================================

    def delete_report(
        self,
        file_name: str,
    ) -> Dict[str, Any]:

        try:

            file_path = (
                ANNUAL_REPORTS_DIR /
                file_name
            )

            if not file_path.exists():

                return {
                    "available": False,
                    "error":
                        "File not found",
                }

            file_path.unlink()

            return {
                "available": True,
                "message":
                    "Report deleted",
            }

        except Exception as e:

            logger.exception(
                "Delete failed"
            )

            return {
                "available": False,
                "error": str(e),
            }


# =============================================================
# TESTING
# =============================================================

if __name__ == "__main__":

    logging.basicConfig(
        level=logging.INFO
    )

    report_service = (
        ReportService()
    )

    result = (
        report_service.find_annual_report(
            company_name="TCS",
            investor_relation_url=(
                "https://www.tcs.com/"
            ),
        )
    )

    print(result)