"""
Path handling utilities - Specifically designed for Chinese paths, Windows long paths, etc.

Consolidates the best implementations from:
- legal_digital_factory: _sanitize_for_filesystem (complete filename sanitization)
- local-knowledge-base: get_db_path (path resolution)
- legal-ops-cn: sanitize_filename (basic cleaning)
"""

import os
import re
import sys
from pathlib import Path
from typing import Optional, Union, Dict


class PathSanitizer:
    """
    Path sanitization utility.

    Handles:
    - Windows reserved names
    - Invalid characters
    - Length limits
    - Platform-specific issues
    """

    # Windows reserved names (cannot be used as filenames)
    WINDOWS_RESERVED = {
        "CON", "PRN", "AUX", "NUL",
        "COM1", "COM2", "COM3", "COM4", "COM5",
        "COM6", "COM7", "COM8", "COM9",
        "LPT1", "LPT2", "LPT3", "LPT4", "LPT5",
        "LPT6", "LPT7", "LPT8", "LPT9",
    }

    # Characters invalid in Windows filenames
    WINDOWS_INVALID_CHARS = r'[<>:"/\\|?*]'

    # Characters invalid in most filesystems
    UNIX_INVALID_CHARS = r'[/\x00]'

    @classmethod
    def sanitize_filename(
        cls,
        name: str,
        max_length: int = 100,
        platform: Optional[str] = None,
        replacement: str = "_",
    ) -> str:
        """
        Sanitize a filename to be safe for the filesystem.

        Args:
            name: Original filename (without directory)
            max_length: Maximum filename length (default 100)
            platform: 'windows', 'unix', or 'auto' (default)
            replacement: Character to replace invalid chars with

        Returns:
            Sanitized filename safe for use

        Examples:
            >>> PathSanitizer.sanitize_filename("file<name>.txt")
            'file_name_.txt'
            >>> PathSanitizer.sanitize_filename("CON")
            '_CON'
            >>> PathSanitizer.sanitize_filename("a" * 150)
            'a...a.txt' (truncated)
        """
        if not name:
            return "unnamed"

        if platform is None or platform == "auto":
            platform = "windows" if os.name == "nt" else "unix"

        # Split into stem and suffix
        path = Path(name)
        suffix = path.suffix
        stem = path.stem

        # Replace invalid characters
        if platform == "windows":
            stem = re.sub(cls.WINDOWS_INVALID_CHARS, replacement, stem)
        else:
            stem = re.sub(cls.UNIX_INVALID_CHARS, replacement, stem)

        # Remove control characters
        stem = re.sub(r"[\x00-\x1f\x7f-\x9f]", "", stem)

        # Handle Windows reserved names
        if platform == "windows":
            if stem.upper() in cls.WINDOWS_RESERVED:
                stem = f"{replacement}{stem}"

        # Clean up edge cases
        stem = stem.strip(" .")  # Remove leading/trailing spaces and dots

        # Handle length limit
        max_stem_length = max_length - len(suffix)
        if len(stem) > max_stem_length:
            stem = stem[:max_stem_length]

        # Ensure we have something
        if not stem:
            stem = "unnamed"

        return f"{stem}{suffix}"

    @classmethod
    def safe_path(cls, path: Union[str, Path]) -> Path:
        """
        Ensure a path is safe to use, handling Windows long paths.

        Windows has a 260 character path limit. This adds the \\?\ prefix
        when needed to enable extended-length paths.

        Args:
            path: Path to make safe

        Returns:
            Safe Path object
        """
        path = Path(path)

        # On Windows, handle long paths
        if os.name == "nt":
            path_str = str(path.resolve())
            if len(path_str) > 260 and not path_str.startswith("\\\\?\\"):
                # Add extended path prefix
                path = Path(f"\\\\?\\{path_str}")

        return path

    @classmethod
    def ensure_dir(cls, path: Union[str, Path]) -> Path:
        """
        Ensure a directory exists, creating it if necessary.

        Args:
            path: Directory path

        Returns:
            Path object for the directory
        """
        path = cls.safe_path(path)
        path.mkdir(parents=True, exist_ok=True)
        return path


class ChinesePathHandler:
    """
    Handler for Chinese path encoding issues, especially on Windows.

    Consolidates best practices from all three skills for handling
    Chinese filenames and paths.
    """

    @staticmethod
    def fix_windows_encoding():
        """
        Fix Windows console UTF-8 encoding.

        Call this at program entry point to ensure proper handling
        of Chinese characters in file paths.

        Example:
            >>> from process_docs.utils import ChinesePathHandler
            >>> ChinesePathHandler.fix_windows_encoding()
        """
        if sys.platform == "win32":
            import codecs
            sys.stdout = codecs.getwriter("utf-8")(sys.stdout.buffer)
            sys.stderr = codecs.getwriter("utf-8")(sys.stderr.buffer)

    @staticmethod
    def validate_path(path: Union[str, Path]) -> Dict[str, any]:
        """
        Validate that a path is accessible.

        Returns a dictionary with validation results:
        - exists: bool
        - is_file: bool
        - is_readable: bool
        - encoding: str
        - error: str (if any)

        Args:
            path: Path to validate

        Returns:
            Dictionary with validation results
        """
        path = Path(path)
        result = {
            "exists": path.exists(),
            "is_file": False,
            "is_readable": False,
            "encoding": sys.getfilesystemencoding(),
            "path_repr": repr(str(path)),
            "error": None,
        }

        if result["exists"]:
            result["is_file"] = path.is_file()

            if result["is_file"]:
                try:
                    # Try to read first byte to verify readability
                    with open(path, "rb") as f:
                        f.read(1)
                    result["is_readable"] = True
                except Exception as e:
                    result["error"] = str(e)

        return result

    @staticmethod
    def get_relative_path(path: Union[str, Path], base: Union[str, Path]) -> str:
        """
        Get relative path, handling Chinese characters properly.

        Args:
            path: Full path
            base: Base directory

        Returns:
            Relative path as string
        """
        try:
            return str(Path(path).relative_to(Path(base)))
        except ValueError:
            # path is not under base
            return str(path)

    @staticmethod
    def encode_for_system(path: Union[str, Path]) -> str:
        """
        Encode path appropriately for the current system.

        On Windows, this may add the extended path prefix.
        On Unix, returns as-is.

        Args:
            path: Path to encode

        Returns:
            Encoded path string
        """
        path = Path(path)

        if os.name == "nt":
            # Windows: use extended path prefix if needed
            path_str = str(path.resolve())
            if len(path_str) > 260 and not path_str.startswith("\\\\?\\"):
                return f"\\\\?\\{path_str}"
            return path_str

        return str(path)


# Convenience function for quick sanitization
def sanitize_filename(
    name: str,
    max_length: int = 100,
    replacement: str = "_",
) -> str:
    """
    Quick access to filename sanitization.

    Args:
        name: Filename to sanitize
        max_length: Maximum length (default 100)
        replacement: Replacement character (default '_')

    Returns:
        Sanitized filename
    """
    return PathSanitizer.sanitize_filename(name, max_length, replacement=replacement)
