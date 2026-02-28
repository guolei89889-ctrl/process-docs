"""
Process Docs - Unified Document Processing Library

A unified document processing library supporting multiple formats (PDF, DOCX, PPTX, etc.)
with OCR capabilities, batch processing with checkpoints, and Chinese path handling.

Quick Start:
    from process_docs import DocumentProcessor

    # Simple usage
    processor = DocumentProcessor()
    result = processor.process("document.pdf")
    print(result.document.content)

    # Batch processing with checkpoint
    results = processor.process_directory(
        "./documents",
        checkpoint_file=".process_checkpoint.json",
        resume=True
    )
    print(f"Success: {results.success}/{results.total}")

Modules:
    - core: Document models and results
    - extractors: Format-specific extractors (PDF, DOCX, PPTX)
    - processing: Batch processing with checkpoints
    - utils: Path utilities, file operations, validators
"""

from .core.document import Document
from .core.result import ProcessingResult, BatchResult, ExtractionResult
from .core.checkpoint import Checkpoint
from .processor import DocumentProcessor, ProcessorConfig
from .processing.batch_processor import BatchProcessor
from .processing.checkpoint_manager import CheckpointManager
from .extractors.composite import AutoExtractor

__version__ = "1.0.0"
__all__ = [
    # Main API
    "DocumentProcessor",
    "ProcessorConfig",
    # Core models
    "Document",
    "ProcessingResult",
    "BatchResult",
    "ExtractionResult",
    "Checkpoint",
    # Processing
    "BatchProcessor",
    "CheckpointManager",
    # Extractors
    "AutoExtractor",
]
