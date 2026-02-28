"""Document extractors for various formats."""

from .base import BaseExtractor, ExtractionError
from .pdf_extractor import PDFExtractor, DoclingPDFExtractor, PDFPlumberExtractor, CompositePDFExtractor
from .docx_extractor import DocxExtractor
from .pptx_extractor import PptxExtractor
from .composite import AutoExtractor

__all__ = [
    "BaseExtractor",
    "ExtractionError",
    "PDFExtractor",
    "DoclingPDFExtractor",
    "PDFPlumberExtractor",
    "CompositePDFExtractor",
    "DocxExtractor",
    "PptxExtractor",
    "AutoExtractor",
]
