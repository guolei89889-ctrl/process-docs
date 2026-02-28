"""
Progress tracking utilities for long-running operations.
"""

import logging
import time
from datetime import datetime, timedelta
from typing import Optional, Callable

logger = logging.getLogger(__name__)


class ProgressTracker:
    """
    Track progress of long-running operations with ETA calculation.

    Example:
        tracker = ProgressTracker(total=100)
        for i in range(100):
            # Do work
            tracker.update(1)
            print(tracker.format_progress())
    """

    def __init__(self, total: int, description: str = "Processing"):
        """
        Initialize progress tracker.

        Args:
            total: Total number of items to process
            description: Description of the operation
        """
        self.total = total
        self.description = description
        self.current = 0
        self.start_time = time.time()
        self.last_update_time = self.start_time

    def update(self, increment: int = 1):
        """Update progress by increment amount."""
        self.current += increment
        self.last_update_time = time.time()

    @property
    def percent(self) -> float:
        """Calculate completion percentage."""
        if self.total == 0:
            return 100.0
        return (self.current / self.total) * 100

    @property
    def elapsed_seconds(self) -> float:
        """Get elapsed time in seconds."""
        return time.time() - self.start_time

    @property
    def eta_seconds(self) -> Optional[float]:
        """Estimate remaining time in seconds."""
        if self.current == 0:
            return None

        elapsed = self.elapsed_seconds
        rate = self.current / elapsed  # items per second
        remaining = self.total - self.current
        return remaining / rate if rate > 0 else None

    def format_progress(self) -> str:
        """Format progress as human-readable string."""
        percent = self.percent
        elapsed = self.elapsed_seconds
        eta = self.eta_seconds

        elapsed_str = self._format_duration(elapsed)
        eta_str = self._format_duration(eta) if eta else "??:??:??"

        return (f"{self.description}: {self.current}/{self.total} "
                f"({percent:.1f}%) | Elapsed: {elapsed_str} | ETA: {eta_str}")

    @staticmethod
    def _format_duration(seconds: float) -> str:
        """Format duration in HH:MM:SS format."""
        td = timedelta(seconds=int(seconds))
        hours, remainder = divmod(td.seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

    def __repr__(self) -> str:
        return self.format_progress()


class ProgressCallback:
    """
    Callback-based progress reporting for integration with external systems.

    Example:
        def on_progress(current, total, message):
            print(f"{current}/{total}: {message}")

        callback = ProgressCallback(on_progress)
        callback.start(total=100)
        for i in range(100):
            callback.update(1, f"Processing item {i}")
        callback.finish()
    """

    def __init__(
        self,
        on_progress: Optional[Callable[[int, int, str], None]] = None,
        on_finish: Optional[Callable[[], None]] = None,
    ):
        self.on_progress = on_progress
        self.on_finish = on_finish
        self.total = 0
        self.current = 0
        self.start_time = None

    def start(self, total: int, message: str = "Started"):
        """Mark operation start."""
        self.total = total
        self.current = 0
        self.start_time = time.time()
        self._notify(message)

    def update(self, increment: int = 1, message: str = ""):
        """Update progress."""
        self.current += increment
        self._notify(message)

    def finish(self, message: str = "Complete"):
        """Mark operation finish."""
        self.current = self.total
        self._notify(message)
        if self.on_finish:
            self.on_finish()

    def _notify(self, message: str):
        """Call progress callback."""
        if self.on_progress:
            self.on_progress(self.current, self.total, message)
