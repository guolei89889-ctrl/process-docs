"""
Document data model - Core representation of a processed document.
"""

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional


@dataclass
class Document:
    """
    Represents a processed document with metadata and content.

    Attributes:
        source_file: Original file path
        format: Document format (pdf, docx, etc.)
        content: Extracted text content (Markdown format)
        title: Document title
        metadata: Additional metadata (pages, tables, etc.)
        processed_at: Processing timestamp
    """

    source_file: str
    format: str
    content: str
    title: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    processed_at: datetime = field(default_factory=datetime.now)

    @classmethod
    def create(
        cls,
        source_file: str,
        format: str,
        content: str,
        title: Optional[str] = None,
        extra: Optional[Dict[str, Any]] = None,
    ) -> "Document":
        """Factory method to create a Document instance."""
        return cls(
            source_file=source_file,
            format=format.lower(),
            content=content,
            title=title or Path(source_file).stem,
            metadata=extra or {},
        )

    @property
    def word_count(self) -> int:
        """Approximate word/character count."""
        return len(self.content.replace(" ", "").replace("\n", ""))

    @property
    def file_name(self) -> str:
        """Get just the file name from source path."""
        return Path(self.source_file).name

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "source_file": self.source_file,
            "format": self.format,
            "title": self.title,
            "content": self.content[:1000] + "..." if len(self.content) > 1000 else self.content,
            "word_count": self.word_count,
            "metadata": self.metadata,
            "processed_at": self.processed_at.isoformat(),
        }

    def __repr__(self) -> str:
        return f"Document({self.file_name}, {self.format}, {self.word_count} chars)"
