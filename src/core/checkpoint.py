"""
Checkpoint model for resumable batch processing.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Set, Dict, Any
from pathlib import Path
import json


@dataclass
class Checkpoint:
    """
    Represents a processing checkpoint for resumable operations.

    Attributes:
        completed: Set of completed file paths
        failed: Set of failed file paths
        timestamp: Last update timestamp
        metadata: Additional checkpoint metadata
    """

    completed: Set[str] = field(default_factory=set)
    failed: Set[str] = field(default_factory=set)
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def is_completed(self, file_path: str) -> bool:
        """Check if a file has been processed successfully."""
        return file_path in self.completed

    def is_failed(self, file_path: str) -> bool:
        """Check if a file has failed processing."""
        return file_path in self.failed

    def mark_completed(self, file_path: str):
        """Mark a file as completed."""
        self.completed.add(file_path)
        self.failed.discard(file_path)
        self.timestamp = datetime.now()

    def mark_failed(self, file_path: str):
        """Mark a file as failed."""
        self.failed.add(file_path)
        self.timestamp = datetime.now()

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "completed": list(self.completed),
            "failed": list(self.failed),
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Checkpoint":
        """Create Checkpoint from dictionary."""
        return cls(
            completed=set(data.get("completed", [])),
            failed=set(data.get("failed", [])),
            timestamp=datetime.fromisoformat(data.get("timestamp", datetime.now().isoformat())),
            metadata=data.get("metadata", {}),
        )

    def save(self, path: Path):
        """Save checkpoint to file."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, path: Path) -> "Checkpoint":
        """Load checkpoint from file."""
        path = Path(path)
        if not path.exists():
            return cls()
        with open(path, "r", encoding="utf-8") as f:
            return cls.from_dict(json.load(f))

    def __repr__(self) -> str:
        return f"Checkpoint(completed={len(self.completed)}, failed={len(self.failed)})"
