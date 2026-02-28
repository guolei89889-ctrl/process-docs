"""
Input validation utilities.
"""

from pathlib import Path
from typing import Union, List, Optional, Tuple


class InputValidator:
    """Validates inputs for document processing."""

    # Supported document formats
    SUPPORTED_EXTENSIONS = {
        ".pdf", ".docx", ".doc", ".pptx", ".ppt",
        ".xlsx", ".xls", ".txt", ".md", ".html", ".htm",
    }

    # Audio formats (for transcription)
    AUDIO_EXTENSIONS = {
        ".mp3", ".wav", ".m4a", ".flac", ".aac", ".wma", ".ogg",
    }

    # Image formats (for OCR)
    IMAGE_EXTENSIONS = {
        ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".webp",
    }

    @classmethod
    def validate_file_path(
        cls,
        file_path: Union[str, Path],
        must_exist: bool = True,
        allowed_extensions: Optional[List[str]] = None,
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate a file path.

        Args:
            file_path: Path to validate
            must_exist: Whether file must exist
            allowed_extensions: List of allowed extensions (None = any)

        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            path = Path(file_path)
        except Exception as e:
            return False, f"Invalid path: {e}"

        if must_exist and not path.exists():
            return False, f"File does not exist: {file_path}"

        if must_exist and not path.is_file():
            return False, f"Path is not a file: {file_path}"

        if allowed_extensions:
            ext = path.suffix.lower()
            if ext not in allowed_extensions:
                return False, f"Unsupported extension '{ext}'. Allowed: {allowed_extensions}"

        return True, None

    @classmethod
    def validate_directory(
        cls,
        directory: Union[str, Path],
        must_exist: bool = True,
        must_be_writable: bool = False,
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate a directory path.

        Args:
            directory: Path to validate
            must_exist: Whether directory must exist
            must_be_writable: Whether directory must be writable

        Returns:
            Tuple of (is_valid, error_message)
        """
        try:
            path = Path(directory)
        except Exception as e:
            return False, f"Invalid directory path: {e}"

        if must_exist and not path.exists():
            return False, f"Directory does not exist: {directory}"

        if must_exist and not path.is_dir():
            return False, f"Path is not a directory: {directory}"

        if must_be_writable and must_exist:
            try:
                # Try to create a test file
                test_file = path / ".write_test"
                test_file.touch()
                test_file.unlink()
            except Exception as e:
                return False, f"Directory is not writable: {e}"

        return True, None

    @classmethod
    def is_supported_document(cls, file_path: Union[str, Path]) -> bool:
        """Check if file has a supported document extension."""
        return Path(file_path).suffix.lower() in cls.SUPPORTED_EXTENSIONS

    @classmethod
    def is_audio_file(cls, file_path: Union[str, Path]) -> bool:
        """Check if file is an audio file."""
        return Path(file_path).suffix.lower() in cls.AUDIO_EXTENSIONS

    @classmethod
    def is_image_file(cls, file_path: Union[str, Path]) -> bool:
        """Check if file is an image."""
        return Path(file_path).suffix.lower() in cls.IMAGE_EXTENSIONS

    @classmethod
    def get_supported_extensions(cls) -> List[str]:
        """Get list of supported document extensions."""
        return sorted(cls.SUPPORTED_EXTENSIONS)

    @classmethod
    def suggest_extension_conversion(cls, file_path: Union[str, Path]) -> Optional[str]:
        """
        Suggest conversion for unsupported formats.

        Returns:
            Suggested conversion command or None
        """
        ext = Path(file_path).suffix.lower()

        conversions = {
            ".doc": "libreoffice --headless --convert-to docx",
            ".ppt": "libreoffice --headless --convert-to pptx",
            ".xls": "libreoffice --headless --convert-to xlsx",
        }

        return conversions.get(ext)
