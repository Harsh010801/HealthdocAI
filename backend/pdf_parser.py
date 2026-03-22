"""
pdf_parser.py — Multi-strategy PDF text extraction
Supports: PyMuPDF (primary), pdfplumber (fallback), OCR (last resort)
"""

import io
import re
import sys
from pathlib import Path
from typing import Optional, Union
from loguru import logger

try:
    import fitz  # PyMuPDF
    FITZ_AVAILABLE = True
except ImportError:
    FITZ_AVAILABLE = False
    logger.warning("PyMuPDF (fitz) not available — falling back to pdfplumber")

try:
    import pdfplumber
    PDFPLUMBER_AVAILABLE = True
except ImportError:
    PDFPLUMBER_AVAILABLE = False
    logger.warning("pdfplumber not available")

try:
    import pytesseract
    from PIL import Image
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False


# ─────────────────────────────────────────────────────────────
#  Page-level data model
# ─────────────────────────────────────────────────────────────
class PageResult:
    def __init__(self, page_num: int, text: str, method: str):
        self.page_num = page_num
        self.text = text.strip()
        self.method = method       # "fitz" | "pdfplumber" | "tesseract"
        self.char_count = len(self.text)

    def __repr__(self):
        return (f"<PageResult p={self.page_num} chars={self.char_count} "
                f"method={self.method}>")


class PDFParseResult:
    def __init__(self, pages: list[PageResult], filename: str = ""):
        self.pages = pages
        self.filename = filename

    @property
    def full_text(self) -> str:
        return "\n\n".join(p.text for p in self.pages if p.text)

    @property
    def total_chars(self) -> int:
        return sum(p.char_count for p in self.pages)

    @property
    def num_pages(self) -> int:
        return len(self.pages)

    def summary(self) -> dict:
        return {
            "filename": self.filename,
            "num_pages": self.num_pages,
            "total_chars": self.total_chars,
            "methods_used": list({p.method for p in self.pages}),
        }


# ─────────────────────────────────────────────────────────────
#  Core parser class
# ─────────────────────────────────────────────────────────────
class PDFParser:
    """
    Multi-strategy PDF text extractor.

    Strategy order:
        1. PyMuPDF (fitz) — fastest, handles most native PDFs
        2. pdfplumber     — better for complex table-heavy layouts
        3. Tesseract OCR  — scanned / image-only PDFs

    If a page returns < MIN_CHARS characters, the parser automatically
    falls through to the next strategy for that page only.
    """

    MIN_CHARS = 50   # characters below which we suspect image-based page

    def __init__(self):
        if not FITZ_AVAILABLE and not PDFPLUMBER_AVAILABLE:
            raise RuntimeError("No PDF parsing library is available. "
                               "Install pymupdf or pdfplumber.")

    # ── Public API ────────────────────────────────────────────
    def parse(self, source: Union[str, Path, bytes]) -> PDFParseResult:
        """
        Parse a PDF from a filepath or raw bytes.
        Returns PDFParseResult with per-page text.
        """
        filename = ""
        if isinstance(source, (str, Path)):
            filename = Path(source).name
            with open(source, "rb") as f:
                pdf_bytes = f.read()
        elif isinstance(source, bytes):
            pdf_bytes = source
        else:
            raise TypeError(f"Unsupported source type: {type(source)}")

        pages = self._extract_pages(pdf_bytes)
        result = PDFParseResult(pages=pages, filename=filename)
        logger.info(f"Parsed '{filename}': {result.num_pages} pages, "
                    f"{result.total_chars} chars")
        return result

    # ── Internal extraction ───────────────────────────────────
    def _extract_pages(self, pdf_bytes: bytes) -> list[PageResult]:
        pages: list[PageResult] = []

        # Try primary extractor
        if FITZ_AVAILABLE:
            pages = self._extract_fitz(pdf_bytes)
        elif PDFPLUMBER_AVAILABLE:
            pages = self._extract_pdfplumber(pdf_bytes)

        # Upgrade any thin pages with fallback methods
        upgraded = []
        for page_result in pages:
            if page_result.char_count < self.MIN_CHARS:
                upgraded_page = self._upgrade_page(
                    pdf_bytes, page_result.page_num, page_result
                )
                upgraded.append(upgraded_page)
            else:
                upgraded.append(page_result)

        return upgraded

    def _extract_fitz(self, pdf_bytes: bytes) -> list[PageResult]:
        results = []
        try:
            doc = fitz.open(stream=pdf_bytes, filetype="pdf")
            for i, page in enumerate(doc, start=1):
                text = page.get_text("text")
                results.append(PageResult(page_num=i, text=text, method="fitz"))
            doc.close()
        except Exception as exc:
            logger.error(f"fitz extraction failed: {exc}")
        return results

    def _extract_pdfplumber(self, pdf_bytes: bytes) -> list[PageResult]:
        results = []
        try:
            with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                for i, page in enumerate(pdf.pages, start=1):
                    text = page.extract_text() or ""
                    results.append(PageResult(page_num=i, text=text, method="pdfplumber"))
        except Exception as exc:
            logger.error(f"pdfplumber extraction failed: {exc}")
        return results

    def _upgrade_page(
        self, pdf_bytes: bytes, page_num: int, original: PageResult
    ) -> PageResult:
        """
        Try alternative parsers for a page that yielded sparse text.
        Falls through: fitz → pdfplumber → tesseract → original.
        """
        # Try pdfplumber if fitz was primary
        if original.method == "fitz" and PDFPLUMBER_AVAILABLE:
            try:
                with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                    page = pdf.pages[page_num - 1]
                    text = page.extract_text() or ""
                    if len(text.strip()) >= self.MIN_CHARS:
                        logger.debug(f"Page {page_num}: upgraded via pdfplumber")
                        return PageResult(page_num=page_num, text=text,
                                          method="pdfplumber")
            except Exception:
                pass

        # Try Tesseract OCR
        if TESSERACT_AVAILABLE and FITZ_AVAILABLE:
            try:
                doc = fitz.open(stream=pdf_bytes, filetype="pdf")
                page = doc[page_num - 1]
                # Render page to high-res image
                mat = fitz.Matrix(2, 2)   # 2× zoom → 144 DPI
                pix = page.get_pixmap(matrix=mat, alpha=False)
                img_bytes = pix.tobytes("png")
                doc.close()

                img = Image.open(io.BytesIO(img_bytes))
                text = pytesseract.image_to_string(img, lang="eng")
                if len(text.strip()) >= self.MIN_CHARS:
                    logger.debug(f"Page {page_num}: upgraded via tesseract OCR")
                    return PageResult(page_num=page_num, text=text, method="tesseract")
            except Exception as exc:
                logger.warning(f"Tesseract failed on page {page_num}: {exc}")

        logger.warning(f"Page {page_num}: low text ({original.char_count} chars), "
                       "no upgrade succeeded — using as-is")
        return original


# ─────────────────────────────────────────────────────────────
#  Module-level singleton
# ─────────────────────────────────────────────────────────────
_parser: Optional[PDFParser] = None

def get_parser() -> PDFParser:
    global _parser
    if _parser is None:
        _parser = PDFParser()
    return _parser

def parse_pdf(source: Union[str, Path, bytes]) -> PDFParseResult:
    """Convenience function — uses the singleton parser."""
    return get_parser().parse(source)
