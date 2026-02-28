"""
Main DocumentProcessor API for process-docs.

Provides a simple, unified interface for document processing.
"""

import logging
import time
from pathlib import Path
from typing import Optional, Union, List, Dict, Any
from dataclasses import dataclass

from .core.document import Document
from .core.result import ProcessingResult, BatchResult
from .core.checkpoint import Checkpoint
from .extractors.composite import AutoExtractor
from .extractors.base import ExtractionResult, ExtractionError
from .processing.batch_processor import BatchProcessor
from .processing.checkpoint_manager import CheckpointManager
from .utils.path_utils import PathSanitizer
from .utils.validators import InputValidator

logger = logging.getLogger(__name__)


@dataclass
class ProcessorConfig:
    """Configuration for DocumentProcessor."""
    enable_ocr: bool = True
    min_extraction_confidence: float = 0.5
    max_file_size_mb: float = 50.0
    output_format: str = "markdown"  # markdown, text, json


class DocumentProcessor:
    """
    Unified document processor with automatic format detection.

    Simple usage:
        processor = DocumentProcessor()
        result = processor.process("document.pdf")
        print(result.content)

    With configuration:
        processor = DocumentProcessor(
            config=ProcessorConfig(enable_ocr=True)
        )

    Batch processing:
        results = processor.process_directory("./documents")
        print(f"Success: {results.success}/{results.total}")

    With checkpoint:
        results = processor.process_directory(
            "./documents",
            checkpoint_file=".process_checkpoint.json",
            resume=True
        )
    """

    def __init__(self, config: Optional[ProcessorConfig] = None):
        """
        Initialize document processor.

        Args:
            config: Processor configuration
        """
        self.config = config or ProcessorConfig()
        self._extractor = AutoExtractor(enable_ocr=self.config.enable_ocr)

    def process(self, file_path: Union[str, Path]) -> ProcessingResult:
        """
        Process a single document.

        Args:
            file_path: Path to document file

        Returns:
            ProcessingResult with document content and metadata
        """
        file_path = Path(file_path)
        start_time = time.time()

        # Validate
        is_valid, error = InputValidator.validate_file_path(file_path)
        if not is_valid:
            return ProcessingResult(
                source_path=file_path,
                success=False,
                error=error,
            )

        # Check file size
        try:
            size_mb = file_path.stat().st_size / (1024 * 1024)
            if size_mb > self.config.max_file_size_mb:
                logger.warning(f"Large file: {file_path.name} ({size_mb:.1f} MB)")
        except Exception:
            pass

        # Extract
        try:
            extraction = self._extractor.extract(file_path)

            # Create Document
            doc = Document.create(
                source_file=str(file_path),
                format=file_path.suffix.lower().lstrip("."),
                content=extraction.content,
                title=file_path.stem,
                extra=extraction.metadata,
            )

            return ProcessingResult(
                source_path=file_path,
                document=doc,
                success=True,
                extractor_used=extraction.method,
                processing_time_seconds=time.time() - start_time,
            )

        except ExtractionError as e:
            logger.error(f"Extraction failed for {file_path}: {e}")
            return ProcessingResult(
                source_path=file_path,
                success=False,
                error=str(e),
                processing_time_seconds=time.time() - start_time,
            )
        except Exception as e:
            logger.error(f"Unexpected error processing {file_path}: {e}")
            return ProcessingResult(
                source_path=file_path,
                success=False,
                error=f"Unexpected error: {e}",
                processing_time_seconds=time.time() - start_time,
            )

    def process_directory(
        self,
        directory: Union[str, Path],
        pattern: Optional[str] = None,
        extensions: Optional[List[str]] = None,
        checkpoint_file: Optional[str] = None,
        resume: bool = True,
        show_progress: bool = True,
    ) -> BatchResult:
        """
        Process all documents in a directory.

        Args:
            directory: Directory to scan
            pattern: Glob pattern (e.g., "*.pdf")
            extensions: List of extensions to match
            checkpoint_file: Path to checkpoint file for resume
            resume: Whether to resume from checkpoint
            show_progress: Show progress bar

        Returns:
            BatchResult with processing statistics
        """
        directory = Path(directory)

        # Create batch processor
        def process_callback(file_path: Path) -> bool:
            result = self.process(file_path)
            return result.success

        batch = BatchProcessor(
            process_callback=process_callback,
            checkpoint_file=checkpoint_file,
            show_progress=show_progress,
            max_file_size_mb=self.config.max_file_size_mb,
        )

        # Process
        return batch.process_directory(
            directory=directory,
            pattern=pattern,
            extensions=extensions,
            skip_completed=resume,
        )

    def process_files(
        self,
        files: List[Union[str, Path]],
        checkpoint_file: Optional[str] = None,
        resume: bool = True,
        show_progress: bool = True,
    ) -> BatchResult:
        """
        Process a list of files.

        Args:
            files: List of file paths
            checkpoint_file: Path to checkpoint file
            resume: Whether to resume from checkpoint
            show_progress: Show progress bar

        Returns:
            BatchResult with processing statistics
        """
        file_paths = [Path(f) for f in files]

        def process_callback(file_path: Path) -> bool:
            result = self.process(file_path)
            return result.success

        batch = BatchProcessor(
            process_callback=process_callback,
            checkpoint_file=checkpoint_file,
            show_progress=show_progress,
            max_file_size_mb=self.config.max_file_size_mb,
        )

        return batch.process_files(file_paths, skip_completed=resume)

    @staticmethod
    def supported_formats() -> List[str]:
        """Get list of supported file formats."""
        return AutoExtractor.supported_extensions()

    @staticmethod
    def validate_file(file_path: Union[str, Path]) -> tuple:
        """
        Validate if a file can be processed.

        Returns:
            Tuple of (is_valid, error_message)
        """
        return InputValidator.validate_file_path(file_path)
