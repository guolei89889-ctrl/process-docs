"""
Auto-detecting composite extractor.

Automatically selects the appropriate extractor based on file extension.
"""

import logging
from pathlib import Path
from typing import Dict, Optional, Type
from .base import BaseExtractor, ExtractionResult, ExtractionError
from .pdf_extractor import PDFExtractor, CompositePDFExtractor
from .docx_extractor import DocxExtractor
from .pptx_extractor import PptxExtractor

logger = logging.getLogger(__name__)


class AutoExtractor(BaseExtractor):
    """
    Automatic extractor that selects the right extractor based on file extension.

    Usage:
        extractor = AutoExtractor()
        result = extractor.extract("document.pdf")
        result = extractor.extract("document.docx")
        result = extractor.extract("document.pptx")
    """

    # Map extensions to extractor classes
    EXTRACTOR_MAP: Dict[str, Type[BaseExtractor]] = {
        ".pdf": CompositePDFExtractor,
        ".docx": DocxExtractor,
        ".doc": DocxExtractor,
        ".pptx": PptxExtractor,
        ".ppt": PptxExtractor,
    }

    def __init__(self, enable_ocr: bool = True):
        self.enable_ocr = enable_ocr
        self._extractors: Dict[str, BaseExtractor] = {}
        self._initialize_extractors()

    def _initialize_extractors(self):
        """Initialize extractor instances."""
        for ext, extractor_class in self.EXTRACTOR_MAP.items():
            if ext not in self._extractors:
                try:
                    if ext == ".pdf":
                        self._extractors[ext] = CompositePDFExtractor(
                            enable_ocr_fallback=self.enable_ocr
                        )
                    else:
                        self._extractors[ext] = extractor_class()
                except Exception as e:
                    logger.warning(f"Failed to initialize extractor for {ext}: {e}")

    def extract(self, file_path: Path) -> ExtractionResult:
        """
        Extract content from file, auto-selecting the appropriate extractor.

        Args:
            file_path: Path to document

        Returns:
            ExtractionResult

        Raises:
            ExtractionError: If no suitable extractor found or extraction fails
        """
        file_path = Path(file_path)
        ext = file_path.suffix.lower()

        # Handle plain text files directly
        if ext == ".txt":
            return self._extract_txt(file_path)
        if ext == ".md":
            return self._extract_md(file_path)
        if ext in [".html", ".htm"]:
            return self._extract_html(file_path)

        # Get appropriate extractor
        extractor = self._extractors.get(ext)
        if extractor is None:
            raise ExtractionError(f"No extractor available for extension: {ext}")

        if not extractor.is_available():
            raise ExtractionError(f"Extractor for {ext} is not available (dependencies missing)")

        return extractor.extract(file_path)

    def _extract_txt(self, file_path: Path) -> ExtractionResult:
        """Extract plain text file."""
        try:
            content = file_path.read_text(encoding="utf-8")
            return ExtractionResult(
                content=content,
                metadata={"lines": content.count("\n") + 1},
                method="text",
                confidence=1.0,
            )
        except Exception as e:
            raise ExtractionError(f"Text extraction failed: {e}")

    def _extract_md(self, file_path: Path) -> ExtractionResult:
        """Extract Markdown file."""
        try:
            content = file_path.read_text(encoding="utf-8")
            return ExtractionResult(
                content=content,
                metadata={
                    "lines": content.count("\n") + 1,
                    "format": "markdown",
                },
                method="markdown",
                confidence=1.0,
            )
        except Exception as e:
            raise ExtractionError(f"Markdown extraction failed: {e}")

    def _extract_html(self, file_path: Path) -> ExtractionResult:
        """Extract HTML file (basic text extraction)."""
        try:
            from html.parser import HTMLParser

            class TextExtractor(HTMLParser):
                def __init__(self):
                    super().__init__()
                    self.texts = []
                    self.skip = False

                def handle_starttag(self, tag, attrs):
                    if tag in ["script", "style"]:
                        self.skip = True

                def handle_endtag(self, tag):
                    if tag in ["script", "style"]:
                        self.skip = False

                def handle_data(self, data):
                    if not self.skip:
                        self.texts.append(data)

            html_content = file_path.read_text(encoding="utf-8")
            parser = TextExtractor()
            parser.feed(html_content)

            content = "\n".join(parser.texts)

            return ExtractionResult(
                content=content,
                metadata={"format": "html"},
                method="html",
                confidence=0.9,
            )
        except Exception as e:
            raise ExtractionError(f"HTML extraction failed: {e}")

    def is_available(self) -> bool:
        """Check if any extractors are available."""
        return any(e.is_available() for e in self._extractors.values())

    @classmethod
    def supported_extensions(cls) -> list:
        """Get list of supported file extensions."""
        return list(cls.EXTRACTOR_MAP.keys()) + [".txt", ".md", ".html", ".htm"]
