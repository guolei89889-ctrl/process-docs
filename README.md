# Process Docs

Unified document processing library for Claude Code skills.

## Overview

This library consolidates document processing functionality from three separate skills:
- **local-knowledge-base**: Document parsing with Docling
- **legal-ops-cn**: OCR processing with PyMuPDF + Tesseract
- **legal_digital_factory**: Path sanitization and batch processing

## Features

- **Multi-format support**: PDF, DOCX, PPTX, TXT, MD, HTML
- **Multiple PDF backends**: Docling → pdfplumber → PyMuPDF → OCR (automatic fallback)
- **Batch processing**: With checkpoints for resumable operations
- **Chinese path handling**: Windows long paths, encoding fixes
- **Graceful interruption**: Ctrl+C saves progress

## Quick Start

```python
from process_docs import DocumentProcessor

# Simple usage
processor = DocumentProcessor()
result = processor.process("document.pdf")
print(result.document.content)

# Batch with checkpoint
results = processor.process_directory(
    "./documents",
    checkpoint_file=".process_checkpoint.json",
    resume=True
)
print(f"Success: {results.success}/{results.total}")
```

## Installation

```bash
# Core dependencies
pip install python-docx python-pptx

# For PDF support (at least one recommended)
pip install docling  # or pdfplumber, or pymupdf

# For OCR support (optional)
pip install pytesseract pdf2image pillow
```

## Tools

- `tools/convert_documents.py`: Convert documents to Markdown
- `tools/verify_output.py`: Verify processing output

## Documentation

See [CLAUDE.md](CLAUDE.md) for full API documentation and usage examples.
