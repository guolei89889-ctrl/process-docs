"""
Processing result models.
"""

from dataclasses import dataclass, field
from typing import Dict, Any, Optional
from pathlib import Path


@dataclass
class ExtractionResult:
    """
    Result from a single document extraction operation.

    Attributes:
        content: Extracted text content
        metadata: Extraction metadata (pages, method, etc.)
        method: Extraction method used (docling, pdfplumber, ocr, etc.)
        confidence: Confidence score (0.0-1.0) for the extraction quality
        success: Whether extraction was successful
        error: Error message if extraction failed
    """

    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    method: str = "unknown"
    confidence: float = 1.0
    success: bool = True
    error: Optional[str] = None

    @classmethod
    def failed(cls, error: str, method: str = "unknown") -> "ExtractionResult":
        """Create a failed extraction result."""
        return cls(
            content="",
            metadata={},
            method=method,
            confidence=0.0,
            success=False,
            error=error,
        )


@dataclass
class ProcessingResult:
    """
    Result from document processing operation.

    Attributes:
        document: Processed document (if successful)
        source_path: Original file path
        success: Whether processing succeeded
        error: Error message if failed
        processing_time_seconds: Time taken to process
    """

    source_path: Path
    document: Optional[Any] = None  # Document object
    success: bool = False
    error: Optional[str] = None
    processing_time_seconds: float = 0.0
    extractor_used: Optional[str] = None

    @property
    def file_name(self) -> str:
        """Get the file name from source path."""
        return self.source_path.name

    def __repr__(self) -> str:
        status = "✓" if self.success else "✗"
        return f"ProcessingResult({status} {self.file_name})"


@dataclass
class BatchResult:
    """Results from a batch processing operation."""

    total: int = 0
    success: int = 0
    failed: int = 0
    skipped: int = 0
    errors: list = field(default_factory=list)
    duration_seconds: float = 0.0

    @property
    def success_rate(self) -> float:
        """Calculate success rate as percentage."""
        if self.total == 0:
            return 0.0
        return (self.success / self.total) * 100

    def __repr__(self) -> str:
        return (
            f"BatchResult(total={self.total}, success={self.success}, "
            f"failed={self.failed}, skipped={self.skipped}, "
            f"success_rate={self.success_rate:.1f}%)"
        )
