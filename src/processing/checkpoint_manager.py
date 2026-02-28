"""
Checkpoint manager for resumable batch processing.
"""

import json
import logging
from pathlib import Path
from typing import Set, Dict, Any, Optional
from datetime import datetime

from ..core.checkpoint import Checkpoint

logger = logging.getLogger(__name__)


class CheckpointManager:
    """
    Manages checkpoints for resumable batch processing.

    Features:
    - Save/load checkpoint state
    - Track completed and failed files
    - Graceful interruption handling
    """

    def __init__(self, checkpoint_file: Optional[str] = None):
        """
        Initialize checkpoint manager.

        Args:
            checkpoint_file: Path to checkpoint file. If None, checkpointing is disabled.
        """
        self.checkpoint_file = Path(checkpoint_file) if checkpoint_file else None
        self._checkpoint = Checkpoint()
        self._load()

    def _load(self):
        """Load existing checkpoint if available."""
        if self.checkpoint_file and self.checkpoint_file.exists():
            try:
                self._checkpoint = Checkpoint.load(self.checkpoint_file)
                logger.info(f"Loaded checkpoint: {len(self._checkpoint.completed)} completed, "
                           f"{len(self._checkpoint.failed)} failed")
            except Exception as e:
                logger.warning(f"Failed to load checkpoint: {e}")
                self._checkpoint = Checkpoint()

    def save(self):
        """Save current checkpoint state."""
        if self.checkpoint_file:
            try:
                self._checkpoint.save(self.checkpoint_file)
            except Exception as e:
                logger.warning(f"Failed to save checkpoint: {e}")

    def is_completed(self, file_path: str) -> bool:
        """Check if file has been successfully processed."""
        return self._checkpoint.is_completed(file_path)

    def is_failed(self, file_path: str) -> bool:
        """Check if file has failed processing."""
        return self._checkpoint.is_failed(file_path)

    def mark_completed(self, file_path: str):
        """Mark file as successfully processed."""
        self._checkpoint.mark_completed(file_path)
        self.save()

    def mark_failed(self, file_path: str, error: Optional[str] = None):
        """Mark file as failed."""
        self._checkpoint.mark_failed(file_path)
        if error and "errors" not in self._checkpoint.metadata:
            self._checkpoint.metadata["errors"] = {}
        if error:
            self._checkpoint.metadata["errors"][file_path] = error
        self.save()

    def reset(self):
        """Reset checkpoint (clear all progress)."""
        self._checkpoint = Checkpoint()
        if self.checkpoint_file and self.checkpoint_file.exists():
            self.checkpoint_file.unlink()

    def get_stats(self) -> Dict[str, int]:
        """Get checkpoint statistics."""
        return {
            "completed": len(self._checkpoint.completed),
            "failed": len(self._checkpoint.failed),
        }

    @property
    def completed(self) -> Set[str]:
        """Get set of completed file paths."""
        return self._checkpoint.completed.copy()

    @property
    def failed(self) -> Set[str]:
        """Get set of failed file paths."""
        return self._checkpoint.failed.copy()
