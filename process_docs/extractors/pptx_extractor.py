"""
PPTX/PPT presentation extractor using python-pptx.
"""

import logging
from pathlib import Path
from .base import BaseExtractor, ExtractionResult, ExtractionError

logger = logging.getLogger(__name__)


class PptxExtractor(BaseExtractor):
    """
    Extractor for PowerPoint presentations (.pptx, .ppt).

    Uses python-pptx for extraction.
    Extracts text from all slides.
    """

    def extract(self, file_path: Path) -> ExtractionResult:
        """Extract content from PPTX file."""
        try:
            from pptx import Presentation

            prs = Presentation(file_path)
            slides_content = []

            for i, slide in enumerate(prs.slides, 1):
                slide_texts = []

                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text.strip():
                        slide_texts.append(shape.text.strip())

                if slide_texts:
                    slides_content.append(f"## Slide {i}\n\n" + "\n".join(slide_texts))

            content = "\n\n".join(slides_content)

            metadata = {
                "slides": len(prs.slides),
                "slide_width": prs.slide_width,
                "slide_height": prs.slide_height,
            }

            # Try to get core properties
            try:
                core_props = prs.core_properties
                if core_props.title:
                    metadata["title"] = core_props.title
                if core_props.author:
                    metadata["author"] = core_props.author
            except Exception:
                pass

            return ExtractionResult(
                content=content,
                metadata=metadata,
                method="python-pptx",
                confidence=0.9 if len(content) > 100 else 0.6,
            )

        except ImportError:
            raise ExtractionError("python-pptx not installed. Run: pip install python-pptx")
        except Exception as e:
            raise ExtractionError(f"PPTX extraction failed: {e}")

    def is_available(self) -> bool:
        try:
            from pptx import Presentation
            return True
        except ImportError:
            return False

    def get_priority(self) -> int:
        return 70
