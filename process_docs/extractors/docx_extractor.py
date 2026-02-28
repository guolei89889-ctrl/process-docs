"""
DOCX/DOC document extractor using python-docx.
"""

import logging
from pathlib import Path
from .base import BaseExtractor, ExtractionResult, ExtractionError

logger = logging.getLogger(__name__)


class DocxExtractor(BaseExtractor):
    """
    Extractor for Word documents (.docx, .doc).

    Uses python-docx for extraction.
    Handles paragraphs and tables.
    """

    def extract(self, file_path: Path) -> ExtractionResult:
        """Extract content from DOCX file."""
        try:
            from docx import Document

            doc = Document(file_path)
            paragraphs = []
            tables_count = 0

            # Extract paragraphs
            for para in doc.paragraphs:
                if para.text.strip():
                    paragraphs.append(para.text.strip())

            # Extract table content
            for table in doc.tables:
                tables_count += 1
                for row in table.rows:
                    row_texts = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                    if row_texts:
                        paragraphs.append(" | ".join(row_texts))

            content = "\n\n".join(paragraphs)

            # Extract document properties if available
            metadata = {
                "paragraphs": len(doc.paragraphs),
                "tables": tables_count,
            }

            # Try to get core properties
            try:
                core_props = doc.core_properties
                if core_props.title:
                    metadata["title"] = core_props.title
                if core_props.author:
                    metadata["author"] = core_props.author
            except Exception:
                pass

            return ExtractionResult(
                content=content,
                metadata=metadata,
                method="python-docx",
                confidence=0.95 if len(content) > 100 else 0.7,
            )

        except ImportError:
            raise ExtractionError("python-docx not installed. Run: pip install python-docx")
        except Exception as e:
            raise ExtractionError(f"DOCX extraction failed: {e}")

    def is_available(self) -> bool:
        try:
            from docx import Document
            return True
        except ImportError:
            return False

    def get_priority(self) -> int:
        return 80
