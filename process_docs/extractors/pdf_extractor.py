"""
PDF extractors with multiple backend support.

Supports:
- Docling (best quality, OCR support, tables)
- PyMuPDF (fast, good for scanned docs with OCR)
- pdfplumber (lightweight, good table extraction)
- OCR fallback for scanned documents
"""

import logging
from pathlib import Path
from typing import Optional, List, Dict, Any
from .base import BaseExtractor, ExtractionResult, ExtractionError

logger = logging.getLogger(__name__)


class DoclingPDFExtractor(BaseExtractor):
    """
    Docling-based PDF extractor.

    Best for: Complex layouts, OCR, table extraction
    Requires: pip install docling
    """

    def __init__(self):
        self._converter = None

    @property
    def converter(self):
        if self._converter is None:
            from docling.document_converter import DocumentConverter
            self._converter = DocumentConverter()
        return self._converter

    def extract(self, file_path: Path) -> ExtractionResult:
        """Extract using Docling."""
        try:
            result = self.converter.convert(str(file_path))
            markdown = result.document.export_to_markdown()

            # Calculate confidence based on content length
            confidence = 0.95 if len(markdown) > 100 else 0.5

            metadata = {
                "pages": len(result.pages) if result.pages else 1,
                "tables": len(result.document.tables) if hasattr(result.document, 'tables') else 0,
                "images": len(result.document.images) if hasattr(result.document, 'images') else 0,
            }

            return ExtractionResult(
                content=markdown,
                metadata=metadata,
                method="docling",
                confidence=confidence,
            )
        except Exception as e:
            logger.warning(f"Docling extraction failed: {e}")
            raise ExtractionError(f"Docling failed: {e}")

    def is_available(self) -> bool:
        try:
            import docling
            return True
        except ImportError:
            return False

    def get_priority(self) -> int:
        return 100  # Highest priority


class PDFPlumberExtractor(BaseExtractor):
    """
    pdfplumber-based PDF extractor.

    Best for: Lightweight, good table extraction
    Requires: pip install pdfplumber
    """

    def extract(self, file_path: Path) -> ExtractionResult:
        """Extract using pdfplumber."""
        try:
            import pdfplumber

            text_parts = []
            tables_count = 0

            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    text = page.extract_text()
                    if text:
                        text_parts.append(text)

                    # Count tables
                    if page.extract_tables():
                        tables_count += len(page.extract_tables())

            content = "\n\n".join(text_parts)

            # Low confidence if little text (might be scanned)
            confidence = 0.7 if len(content) > 500 else 0.3

            return ExtractionResult(
                content=content,
                metadata={"pages": len(pdf.pages), "tables": tables_count},
                method="pdfplumber",
                confidence=confidence,
            )
        except Exception as e:
            logger.warning(f"pdfplumber extraction failed: {e}")
            raise ExtractionError(f"pdfplumber failed: {e}")

    def is_available(self) -> bool:
        try:
            import pdfplumber
            return True
        except ImportError:
            return False

    def get_priority(self) -> int:
        return 50


class PyMuPDFExtractor(BaseExtractor):
    """
    PyMuPDF (fitz) based PDF extractor.

    Best for: Fast extraction, good base for OCR
    Requires: pip install pymupdf
    """

    def __init__(self, use_ocr: bool = False, ocr_language: str = 'chi_sim+eng'):
        self.use_ocr = use_ocr
        self.ocr_language = ocr_language

    def extract(self, file_path: Path) -> ExtractionResult:
        """Extract using PyMuPDF."""
        try:
            import fitz  # PyMuPDF

            doc = fitz.open(file_path)
            text_parts = []

            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                text = page.get_text()

                if text.strip():
                    text_parts.append(text)
                elif self.use_ocr:
                    # Try OCR on empty page
                    ocr_text = self._ocr_page(page)
                    if ocr_text:
                        text_parts.append(ocr_text)

            content = "\n\n".join(text_parts)
            confidence = 0.8 if len(content) > 500 else 0.4

            return ExtractionResult(
                content=content,
                metadata={"pages": len(doc)},
                method="pymupdf" + ("+ocr" if self.use_ocr else ""),
                confidence=confidence,
            )
        except Exception as e:
            logger.warning(f"PyMuPDF extraction failed: {e}")
            raise ExtractionError(f"PyMuPDF failed: {e}")

    def _ocr_page(self, page) -> Optional[str]:
        """OCR a single page using pytesseract."""
        try:
            import pytesseract
            from PIL import Image

            pix = page.get_pixmap(dpi=300)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            return pytesseract.image_to_string(img, lang=self.ocr_language)
        except Exception as e:
            logger.debug(f"OCR failed for page: {e}")
            return None

    def is_available(self) -> bool:
        try:
            import fitz
            return True
        except ImportError:
            return False

    def get_priority(self) -> int:
        return 75


class OCRPDFExtractor(BaseExtractor):
    """
    OCR-only PDF extractor for scanned documents.

    Best for: Scanned documents, images
    Requires: pip install pytesseract pdf2image pillow
    """

    def __init__(self, language: str = 'chi_sim+eng', dpi: int = 300):
        self.language = language
        self.dpi = dpi

    def extract(self, file_path: Path) -> ExtractionResult:
        """Extract using OCR."""
        try:
            from pdf2image import convert_from_path
            import pytesseract

            images = convert_from_path(file_path, dpi=self.dpi)
            text_parts = []

            for i, img in enumerate(images):
                text = pytesseract.image_to_string(img, lang=self.language)
                if text.strip():
                    text_parts.append(text)

            content = "\n\n".join(text_parts)

            return ExtractionResult(
                content=content,
                metadata={"pages": len(images), "ocr": True, "dpi": self.dpi},
                method="ocr",
                confidence=0.85 if len(content) > 200 else 0.5,
            )
        except Exception as e:
            logger.warning(f"OCR extraction failed: {e}")
            raise ExtractionError(f"OCR failed: {e}")

    def is_available(self) -> bool:
        try:
            import pytesseract
            from pdf2image import convert_from_path
            return True
        except ImportError:
            return False

    def get_priority(self) -> int:
        return 25


class CompositePDFExtractor(BaseExtractor):
    """
    Composite PDF extractor that tries multiple methods.

    Strategy:
    1. Try Docling first (best quality)
    2. If low confidence or fails, try pdfplumber
    3. If still low confidence, try OCR
    """

    def __init__(
        self,
        min_confidence: float = 0.5,
        enable_ocr_fallback: bool = True,
        preferred_order: Optional[List[str]] = None,
    ):
        self.min_confidence = min_confidence
        self.enable_ocr_fallback = enable_ocr_fallback
        self.preferred_order = preferred_order or ["docling", "pdfplumber", "pymupdf"]
        self._extractors: List[BaseExtractor] = []
        self._initialize_extractors()

    def _initialize_extractors(self):
        """Initialize available extractors in priority order."""
        extractor_classes = {
            "docling": DoclingPDFExtractor,
            "pdfplumber": PDFPlumberExtractor,
            "pymupdf": PyMuPDFExtractor,
        }

        for name in self.preferred_order:
            if name in extractor_classes:
                extractor = extractor_classes[name]()
                if extractor.is_available():
                    self._extractors.append(extractor)
                    logger.debug(f"Added PDF extractor: {name}")

        if not self._extractors:
            logger.warning("No PDF extractors available!")

    def extract(self, file_path: Path) -> ExtractionResult:
        """Extract with fallback strategy."""
        last_error = None

        for extractor in self._extractors:
            try:
                result = extractor.extract(file_path)

                # If confidence is good enough, return immediately
                if result.confidence >= self.min_confidence:
                    return result

                # Low confidence - might be scanned, try OCR
                if self.enable_ocr_fallback and result.confidence < self.min_confidence:
                    logger.info(f"Low confidence ({result.confidence:.2f}), trying OCR...")
                    ocr_result = self._try_ocr(file_path)
                    if ocr_result and ocr_result.confidence > result.confidence:
                        return ocr_result

                # Return what we have (better than nothing)
                return result

            except Exception as e:
                last_error = e
                logger.warning(f"Extractor {extractor.__class__.__name__} failed: {e}")
                continue

        # All extractors failed
        if self.enable_ocr_fallback:
            ocr_result = self._try_ocr(file_path)
            if ocr_result:
                return ocr_result

        raise ExtractionError(f"All extractors failed. Last error: {last_error}")

    def _try_ocr(self, file_path: Path) -> Optional[ExtractionResult]:
        """Try OCR extraction."""
        ocr = OCRPDFExtractor()
        if ocr.is_available():
            try:
                return ocr.extract(file_path)
            except Exception as e:
                logger.warning(f"OCR fallback failed: {e}")
        return None

    def is_available(self) -> bool:
        return len(self._extractors) > 0 or OCRPDFExtractor().is_available()


# Alias for convenience
PDFExtractor = CompositePDFExtractor
