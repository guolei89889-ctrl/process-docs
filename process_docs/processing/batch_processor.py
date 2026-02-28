"""
Batch processor with checkpoint support and graceful interruption.

Consolidates best practices from:
- local-knowledge-base: tqdm progress bar
- legal_digital_factory: basic stats tracking
- legal-ops-cn: retry logic (via utils)
"""

import signal
import logging
import time
from pathlib import Path
from typing import Callable, List, Optional, Union
from datetime import datetime
from tqdm import tqdm

from ..core.result import BatchResult
from ..utils.validators import InputValidator
from ..utils.file_utils import FileUtils
from .checkpoint_manager import CheckpointManager
from .progress_tracker import ProgressTracker

logger = logging.getLogger(__name__)


class BatchProcessor:
    """
    Batch document processor with checkpoint and progress tracking.

    Features:
    - Checkpoint/resume capability
    - Single file failure isolation
    - Graceful interruption (Ctrl+C)
    - Progress bar display
    - Large file warnings
    - Optional retry on failure

    Example:
        def process_file(path: Path) -> bool:
            # Your processing logic
            return True  # or False on failure

        batch = BatchProcessor(
            process_callback=process_file,
            checkpoint_file=".process_checkpoint.json"
        )

        result = batch.process_directory("./documents", pattern="*.pdf")
        print(f"Processed: {result.success}/{result.total}")
    """

    def __init__(
        self,
        process_callback: Callable[[Path], bool],
        checkpoint_file: Optional[str] = None,
        show_progress: bool = True,
        max_file_size_mb: float = 50.0,
        retry_attempts: int = 1,
        retry_delay: float = 1.0,
    ):
        """
        Initialize batch processor.

        Args:
            process_callback: Function to process each file, returns success bool
            checkpoint_file: Path to checkpoint file for resume capability
            show_progress: Whether to show tqdm progress bar
            max_file_size_mb: Warn if file exceeds this size
            retry_attempts: Number of retry attempts on failure
            retry_delay: Delay between retries in seconds
        """
        self.process_callback = process_callback
        self.checkpoint = CheckpointManager(checkpoint_file)
        self.show_progress = show_progress
        self.max_file_size_mb = max_file_size_mb
        self.retry_attempts = retry_attempts
        self.retry_delay = retry_delay
        self._interrupted = False
        self._setup_signal_handler()

    def _setup_signal_handler(self):
        """Setup graceful interruption handling."""
        def signal_handler(signum, frame):
            logger.warning("\nReceived interrupt signal, saving checkpoint...")
            self._interrupted = True

        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)

    def process_files(
        self,
        files: List[Path],
        skip_completed: bool = True,
        retry_failed: bool = False,
    ) -> BatchResult:
        """
        Process a list of files.

        Args:
            files: List of file paths to process
            skip_completed: Skip files already in checkpoint
            retry_failed: Retry files that previously failed

        Returns:
            BatchResult with processing statistics
        """
        start_time = time.time()
        result = BatchResult(total=len(files))

        # Filter files based on checkpoint
        files_to_process = self._filter_files(files, skip_completed, retry_failed)

        if not files_to_process:
            logger.info("No files to process (all completed or skipped)")
            return result

        logger.info(f"Processing {len(files_to_process)}/{len(files)} files")

        # Setup progress tracking
        iterator = tqdm(files_to_process, desc="Processing") if self.show_progress else files_to_process

        for file_path in iterator:
            if self._interrupted:
                logger.warning(f"\nInterrupted. Progress saved to checkpoint.")
                break

            # Check file size and warn if large
            self._check_file_size(file_path)

            # Process with optional retry
            success, error = self._process_with_retry(file_path)

            if success:
                result.success += 1
                self.checkpoint.mark_completed(str(file_path))
            else:
                result.failed += 1
                result.errors.append({
                    "file": str(file_path),
                    "error": error,
                    "timestamp": datetime.now().isoformat(),
                })
                self.checkpoint.mark_failed(str(file_path), error)

        result.duration_seconds = time.time() - start_time
        result.skipped = len(files) - len(files_to_process)

        logger.info(f"Batch complete: {result}")
        return result

    def process_directory(
        self,
        directory: Union[str, Path],
        pattern: Optional[str] = None,
        extensions: Optional[List[str]] = None,
        recursive: bool = True,
        skip_completed: bool = True,
    ) -> BatchResult:
        """
        Process all matching files in a directory.

        Args:
            directory: Directory to scan
            pattern: Glob pattern (e.g., "*.pdf")
            extensions: List of extensions to match (alternative to pattern)
            recursive: Search subdirectories
            skip_completed: Skip files already in checkpoint

        Returns:
            BatchResult with processing statistics
        """
        directory = Path(directory)

        if not directory.exists():
            raise FileNotFoundError(f"Directory not found: {directory}")

        # Find files
        if pattern:
            if recursive:
                files = list(directory.rglob(pattern))
            else:
                files = list(directory.glob(pattern))
        elif extensions:
            files = FileUtils.find_files(directory, extensions, recursive=recursive)
        else:
            files = FileUtils.find_files(
                directory,
                InputValidator.get_supported_extensions(),
                recursive=recursive,
            )

        files = sorted(set(files))
        logger.info(f"Found {len(files)} files in {directory}")

        return self.process_files(files, skip_completed=skip_completed)

    def _filter_files(
        self,
        files: List[Path],
        skip_completed: bool,
        retry_failed: bool,
    ) -> List[Path]:
        """Filter files based on checkpoint state."""
        filtered = []

        for file_path in files:
            file_str = str(file_path)

            if self.checkpoint.is_completed(file_str):
                if skip_completed:
                    continue

            if self.checkpoint.is_failed(file_str):
                if not retry_failed:
                    continue

            filtered.append(file_path)

        return filtered

    def _process_with_retry(self, file_path: Path) -> tuple:
        """
        Process a file with retry logic.

        Returns:
            Tuple of (success: bool, error: str)
        """
        last_error = None

        for attempt in range(self.retry_attempts):
            try:
                success = self.process_callback(file_path)
                if success:
                    return True, None
                else:
                    last_error = "Process returned False"
            except Exception as e:
                last_error = str(e)
                logger.warning(f"Attempt {attempt + 1}/{self.retry_attempts} failed: {e}")

            if attempt < self.retry_attempts - 1:
                time.sleep(self.retry_delay * (attempt + 1))  # Increasing delay

        return False, last_error

    def _check_file_size(self, file_path: Path):
        """Warn if file is very large."""
        try:
            size_mb = FileUtils.get_file_size_mb(file_path)
            if size_mb > self.max_file_size_mb:
                logger.warning(f"Large file: {file_path.name} ({size_mb:.1f} MB)")
        except Exception:
            pass

    def get_stats(self) -> dict:
        """Get current processing statistics from checkpoint."""
        return self.checkpoint.get_stats()

    def reset_checkpoint(self):
        """Reset checkpoint (clear all progress)."""
        self.checkpoint.reset()
