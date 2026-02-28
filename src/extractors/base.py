"""
Base extractor class and exceptions.
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional, Dict, Any
from dataclasses import dataclass


@dataclass
class ExtractionResult:
    """Result from document extraction."""
    content: str
    metadata: Dict[str, Any]
    method: str
    confidence: float = 1.0
    success: bool = True
    error: Optional[str] = None


class ExtractionError(Exception):
    """Raised when document extraction fails."""
    pass


class BaseExtractor(ABC):
    """
    Abstract base class for document extractors.

    All extractors must implement:
    - extract(file_path) -> ExtractionResult
    - is_available() -> bool
    """

    @abstractmethod
    def extract(self, file_path: Path) -> ExtractionResult:
        """
        Extract content from a document.

        Args:
            file_path: Path to the document file

        Returns:
            ExtractionResult with content and metadata

        Raises:
            ExtractionError: If extraction fails
        """
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """
        Check if this extractor is available (dependencies installed).

        Returns:
            True if extractor can be used
        """
        pass

    def get_priority(self) -> int:
        """
        Get extractor priority for fallback ordering.

        Returns:
            Priority value (higher = preferred)
        """
        return 0
