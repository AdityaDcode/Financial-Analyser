import json
import logging
import re
from pathlib import Path
from typing import Dict, List, Any

import fitz  # PyMuPDF


logger = logging.getLogger(__name__)


class PDFParser:
    """
    Production-grade PDF parser for Annual Reports.

    Features:
    - Fast PDF text extraction
    - Page-wise extraction
    - Text cleaning
    - OCR-noise reduction
    - Structured output
    - Metadata extraction
    - Safe error handling
    """

    def __init__(
        self,
        parsed_reports_dir: str = "data/parsed_reports",
    ) -> None:

        self.parsed_reports_dir = Path(parsed_reports_dir)

        self.raw_text_dir = self.parsed_reports_dir / "raw_text"

        self.raw_text_dir.mkdir(parents=True, exist_ok=True)

    # =========================================================
    # MAIN ENTRY
    # =========================================================

    def parse_annual_report(
        self,
        pdf_path: str,
        company_name: str | None = None,
        year: int | None = None,
        save_output: bool = True,
    ) -> Dict[str, Any]:

        pdf_path_obj = Path(pdf_path)

        if not pdf_path_obj.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")

        logger.info(f"Starting PDF parsing: {pdf_path}")

        try:
            doc = fitz.open(pdf_path)

        except Exception as e:
            logger.exception("Failed to open PDF")
            raise RuntimeError(f"Unable to open PDF: {str(e)}")

        parsed_pages: List[Dict[str, Any]] = []

        full_text_parts: List[str] = []

        total_pages = len(doc)

        metadata = self.extract_metadata(doc)

        logger.info(f"Total pages detected: {total_pages}")

        for page_number in range(total_pages):

            try:
                page = doc.load_page(page_number)

                raw_text = page.get_text("text")

                cleaned_text = self.clean_text(raw_text)

                if cleaned_text.strip():

                    parsed_pages.append(
                        {
                            "page_number": page_number + 1,
                            "text": cleaned_text,
                            "char_count": len(cleaned_text),
                        }
                    )

                    full_text_parts.append(cleaned_text)

                logger.info(f"Processed page {page_number + 1}")

            except Exception as e:
                logger.exception(
                    f"Failed to process page {page_number + 1}"
                )

        doc.close()

        full_text = "\n\n".join(full_text_parts)

        parsed_data = {
            "company_name": company_name,
            "year": year,
            "file_name": pdf_path_obj.name,
            "file_path": str(pdf_path_obj.resolve()),
            "total_pages": total_pages,
            "metadata": metadata,
            "full_text": full_text,
            "pages": parsed_pages,
            "text_length": len(full_text),
        }

        if save_output:
            self.save_parsed_output(parsed_data, pdf_path_obj.stem)

        logger.info("PDF parsing completed successfully")

        return parsed_data

    # =========================================================
    # METADATA EXTRACTION
    # =========================================================

    def extract_metadata(
        self,
        doc: fitz.Document,
    ) -> Dict[str, Any]:

        metadata = doc.metadata or {}

        return {
            "title": metadata.get("title"),
            "author": metadata.get("author"),
            "subject": metadata.get("subject"),
            "creator": metadata.get("creator"),
            "producer": metadata.get("producer"),
            "creation_date": metadata.get("creationDate"),
            "modification_date": metadata.get("modDate"),
        }

    # =========================================================
    # TEXT CLEANING
    # =========================================================

    def clean_text(
        self,
        text: str,
    ) -> str:

        if not text:
            return ""

        # Remove null bytes
        text = text.replace("\x00", " ")

        # Remove excessive whitespace
        text = re.sub(r"[ \t]+", " ", text)

        # Remove repeated dots
        text = re.sub(r"\.{3,}", " ", text)

        # Remove repeated underscores
        text = re.sub(r"_{2,}", " ", text)

        # Remove repeated hyphens
        text = re.sub(r"-{2,}", "-", text)

        # Remove page separators
        text = re.sub(r"\f", " ", text)

        # Remove broken OCR artifacts
        text = re.sub(r"[^\x00-\x7F]+", " ", text)

        # Normalize newlines
        text = re.sub(r"\n{3,}", "\n\n", text)

        # Remove trailing spaces
        text = "\n".join(line.strip() for line in text.splitlines())

        return text.strip()

    # =========================================================
    # PAGE EXTRACTION
    # =========================================================

    def extract_page_text(
        self,
        pdf_path: str,
        page_number: int,
    ) -> str:

        pdf_path_obj = Path(pdf_path)

        if not pdf_path_obj.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")

        try:
            doc = fitz.open(pdf_path)

            if page_number < 1 or page_number > len(doc):
                raise ValueError(
                    f"Invalid page number: {page_number}"
                )

            page = doc.load_page(page_number - 1)

            text = page.get_text("text")

            cleaned_text = self.clean_text(text)

            doc.close()

            return cleaned_text

        except Exception as e:
            logger.exception("Failed extracting page text")
            raise RuntimeError(str(e))

    # =========================================================
    # SEARCH TEXT IN PDF
    # =========================================================

    def search_keyword(
        self,
        parsed_data: Dict[str, Any],
        keyword: str,
    ) -> List[Dict[str, Any]]:

        results = []

        keyword_lower = keyword.lower()

        for page in parsed_data.get("pages", []):

            page_text = page["text"]

            if keyword_lower in page_text.lower():

                results.append(
                    {
                        "page_number": page["page_number"],
                        "matched_keyword": keyword,
                        "preview": self.generate_preview(
                            page_text,
                            keyword,
                        ),
                    }
                )

        return results

    # =========================================================
    # PREVIEW GENERATOR
    # =========================================================

    def generate_preview(
        self,
        text: str,
        keyword: str,
        preview_length: int = 300,
    ) -> str:

        keyword_lower = keyword.lower()

        lower_text = text.lower()

        index = lower_text.find(keyword_lower)

        if index == -1:
            return text[:preview_length]

        start = max(0, index - 100)

        end = min(len(text), index + preview_length)

        return text[start:end].replace("\n", " ")

    # =========================================================
    # SAVE PARSED OUTPUT
    # =========================================================

    def save_parsed_output(
        self,
        parsed_data: Dict[str, Any],
        output_name: str,
    ) -> str:

        output_file = self.raw_text_dir / f"{output_name}.json"

        try:

            with open(
                output_file,
                "w",
                encoding="utf-8",
            ) as file_obj:

                json.dump(
                    parsed_data,
                    file_obj,
                    indent=4,
                    ensure_ascii=False,
                )

            logger.info(f"Saved parsed output: {output_file}")

            return str(output_file.resolve())

        except Exception as e:
            logger.exception("Failed saving parsed output")
            raise RuntimeError(str(e))

    # =========================================================
    # QUICK SUMMARY
    # =========================================================

    def generate_basic_summary(
        self,
        parsed_data: Dict[str, Any],
    ) -> Dict[str, Any]:

        full_text = parsed_data.get("full_text", "")

        words = full_text.split()

        return {
            "total_pages": parsed_data.get("total_pages"),
            "total_words": len(words),
            "total_characters": len(full_text),
            "estimated_read_time_minutes": round(len(words) / 200),
        }


# =============================================================
# TESTING
# =============================================================

if __name__ == "__main__":

    logging.basicConfig(level=logging.INFO)

    parser = PDFParser()

    result = parser.parse_annual_report(
        pdf_path="data/annual_reports/sample_report.pdf",
        company_name="Sample Company",
        year=2024,
    )

    print(json.dumps(result["metadata"], indent=4))