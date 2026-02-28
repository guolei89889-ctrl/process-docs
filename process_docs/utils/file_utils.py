"""
File operation utilities.
"""

import hashlib
import shutil
from pathlib import Path
from typing import Union, Optional, List


class FileUtils:
    """Utility class for common file operations."""

    @staticmethod
    def get_file_hash(file_path: Union[str, Path], algorithm: str = "sha256") -> str:
        """
        Calculate file hash.

        Args:
            file_path: Path to file
            algorithm: Hash algorithm (sha256, md5, sha1)

        Returns:
            Hex digest of file hash (first 16 chars)
        """
        file_path = Path(file_path)
        hasher = hashlib.new(algorithm)

        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                hasher.update(chunk)

        return hasher.hexdigest()[:16]

    @staticmethod
    def get_file_size_mb(file_path: Union[str, Path]) -> float:
        """Get file size in megabytes."""
        file_path = Path(file_path)
        return file_path.stat().st_size / (1024 * 1024)

    @staticmethod
    def copy_with_metadata(
        source: Union[str, Path],
        destination: Union[str, Path],
        preserve_timestamps: bool = True,
    ) -> Path:
        """
        Copy file preserving metadata.

        Args:
            source: Source file path
            destination: Destination file path
            preserve_timestamps: Whether to preserve timestamps

        Returns:
            Path to copied file
        """
        source = Path(source)
        destination = Path(destination)

        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)

        return destination

    @staticmethod
    def move_with_fallback(
        source: Union[str, Path],
        destination: Union[str, Path],
    ) -> Optional[Path]:
        """
        Move file with fallback to copy+delete if move fails.

        Args:
            source: Source file path
            destination: Destination file path

        Returns:
            Path to moved file, or None if failed
        """
        source = Path(source)
        destination = Path(destination)

        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(source), str(destination))
            return destination
        except Exception:
            try:
                shutil.copy2(source, destination)
                source.unlink()
                return destination
            except Exception:
                return None

    @staticmethod
    def find_files(
        directory: Union[str, Path],
        extensions: Optional[List[str]] = None,
        pattern: Optional[str] = None,
        recursive: bool = True,
    ) -> List[Path]:
        """
        Find files in directory matching criteria.

        Args:
            directory: Directory to search
            extensions: List of extensions (e.g., ['.pdf', '.docx'])
            pattern: Glob pattern to match
            recursive: Whether to search recursively

        Returns:
            List of matching file paths
        """
        directory = Path(directory)

        if not directory.exists():
            return []

        files = []

        if pattern:
            if recursive:
                files = list(directory.rglob(pattern))
            else:
                files = list(directory.glob(pattern))
        elif extensions:
            for ext in extensions:
                if recursive:
                    files.extend(directory.rglob(f"*{ext}"))
                else:
                    files.extend(directory.glob(f"*{ext}"))
        else:
            if recursive:
                files = [f for f in directory.rglob("*") if f.is_file()]
            else:
                files = [f for f in directory.iterdir() if f.is_file()]

        return sorted(set(files))

    @staticmethod
    def is_large_file(file_path: Union[str, Path], threshold_mb: float = 50.0) -> bool:
        """Check if file exceeds size threshold."""
        return FileUtils.get_file_size_mb(file_path) > threshold_mb

    @staticmethod
    def safe_read_text(
        file_path: Union[str, Path],
        encoding: str = "utf-8",
        fallback_encodings: Optional[List[str]] = None,
    ) -> str:
        """
        Read text file with automatic encoding fallback.

        Args:
            file_path: Path to file
            encoding: Primary encoding to try
            fallback_encodings: List of fallback encodings

        Returns:
            File contents as string
        """
        file_path = Path(file_path)
        fallback_encodings = fallback_encodings or ["gbk", "gb2312", "latin-1"]

        encodings = [encoding] + fallback_encodings

        for enc in encodings:
            try:
                return file_path.read_text(encoding=enc)
            except UnicodeDecodeError:
                continue

        # If all fail, read as binary and decode with errors='replace'
        return file_path.read_bytes().decode("utf-8", errors="replace")
