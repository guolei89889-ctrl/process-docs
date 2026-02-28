# Process Docs Skill

## Purpose

Unified document processing library that consolidates functionality from three separate skills:
- **local-knowledge-base**: Document parsing with Docling
- **legal-ops-cn**: OCR processing with PyMuPDF + Tesseract
- **legal_digital_factory**: Path sanitization and batch processing

**Key Features:**
- Multi-format document extraction (PDF, DOCX, PPTX, TXT, MD, HTML)
- Multiple PDF backends with automatic fallback (Docling → pdfplumber → PyMuPDF → OCR)
- Batch processing with checkpoints (resume interrupted operations)
- Chinese path handling (Windows long paths, encoding)
- Graceful interruption handling (Ctrl+C saves progress)

## When to Activate

Activate this skill when the user wants to:
1. Extract text from documents (PDF, DOCX, PPTX, etc.)
2. Process documents in batch with progress tracking
3. Handle Chinese file paths correctly
4. Implement resumable batch processing with checkpoints
5. Replace duplicate document processing code across skills

## Installation

```bash
# Core dependencies (required)
pip install python-docx python-pptx

# For PDF support (at least one recommended)
pip install docling           # Best quality, OCR support
pip install pdfplumber        # Lightweight, good tables
pip install pymupdf           # Fast, good base for OCR

# For OCR support (optional)
pip install pytesseract pdf2image pillow

# For batch processing progress bar
pip install tqdm
```

## Quick Start

### Simple Single File Processing

```python
from process_docs import DocumentProcessor

processor = DocumentProcessor()
result = processor.process("document.pdf")

if result.success:
    print(f"Content: {result.document.content[:500]}...")
    print(f"Method used: {result.extractor_used}")
else:
    print(f"Error: {result.error}")
```

### Batch Processing with Checkpoint

```python
from process_docs import DocumentProcessor

processor = DocumentProcessor()

# Process directory with resume capability
results = processor.process_directory(
    directory="./documents",
    pattern="*.pdf",
    checkpoint_file=".process_checkpoint.json",
    resume=True,
    show_progress=True
)

print(f"Success: {results.success}")
print(f"Failed: {results.failed}")
print(f"Skipped: {results.skipped}")
print(f"Success rate: {results.success_rate:.1f}%")
```

### Using BatchProcessor Directly

```python
from process_docs import BatchProcessor
from pathlib import Path

def my_process_function(file_path: Path) -> bool:
    # Your custom processing logic
    print(f"Processing: {file_path}")
    return True

batch = BatchProcessor(
    process_callback=my_process_function,
    checkpoint_file=".my_checkpoint.json",
    show_progress=True,
    max_file_size_mb=50.0,
    retry_attempts=2
)

# Process specific files
files = [Path("a.pdf"), Path("b.docx")]
results = batch.process_files(files)

# Or process entire directory
results = batch.process_directory("./docs", extensions=[".pdf", ".docx"])
```

## Supported Formats

| Format | Extensions | Backend | OCR Support |
|--------|-----------|---------|-------------|
| PDF | .pdf | Docling / pdfplumber / PyMuPDF | Yes (via Docling or OCR fallback) |
| Word | .docx, .doc | python-docx | No |
| PowerPoint | .pptx, .ppt | python-pptx | No |
| Text | .txt | Native | No |
| Markdown | .md | Native | No |
| HTML | .html, .htm | Native | No |

## API Reference

### DocumentProcessor

Main entry point for document processing.

```python
from process_docs import DocumentProcessor, ProcessorConfig

# Default configuration
processor = DocumentProcessor()

# Custom configuration
config = ProcessorConfig(
    enable_ocr=True,                    # Enable OCR fallback for scanned PDFs
    min_extraction_confidence=0.5,      # Minimum confidence threshold
    max_file_size_mb=50.0,              # Warn if file exceeds this size
    output_format="markdown"            # Output format
)
processor = DocumentProcessor(config=config)
```

#### Methods

**process(file_path)**
- Process a single file
- Returns: `ProcessingResult`

**process_directory(directory, pattern=None, extensions=None, checkpoint_file=None, resume=True, show_progress=True)**
- Process all matching files in a directory
- Returns: `BatchResult`

**process_files(files, checkpoint_file=None, resume=True, show_progress=True)**
- Process a list of files
- Returns: `BatchResult`

**supported_formats()**
- Get list of supported file extensions
- Returns: `List[str]`

### BatchProcessor

Low-level batch processing with checkpoint support.

```python
from process_docs import BatchProcessor

batch = BatchProcessor(
    process_callback=your_function,     # Required: function taking Path, returning bool
    checkpoint_file="checkpoint.json",  # Optional: for resume capability
    show_progress=True,                 # Show tqdm progress bar
    max_file_size_mb=50.0,              # Large file warning threshold
    retry_attempts=1,                   # Retry failed files
    retry_delay=1.0                     # Delay between retries (seconds)
)
```

#### Methods

**process_files(files, skip_completed=True, retry_failed=False)**
- Process list of files
- Returns: `BatchResult`

**process_directory(directory, pattern=None, extensions=None, recursive=True, skip_completed=True)**
- Process all files in directory
- Returns: `BatchResult`

**get_stats()**
- Get checkpoint statistics
- Returns: `dict`

**reset_checkpoint()**
- Clear checkpoint (start fresh)

### Path Utilities

```python
from process_docs.utils import PathSanitizer, ChinesePathHandler

# Sanitize filename for filesystem
safe_name = PathSanitizer.sanitize_filename("file<name>.txt")
# Result: "file_name_.txt"

# Handle Windows long paths
safe_path = PathSanitizer.safe_path("/very/long/path/...")

# Fix Windows console encoding for Chinese paths
ChinesePathHandler.fix_windows_encoding()

# Validate path accessibility
result = ChinesePathHandler.validate_path("/path/to/file.pdf")
# Returns: {'exists': True, 'is_file': True, 'is_readable': True, ...}
```

## Checkpoint System

Checkpoints enable resumable batch processing. If interrupted, processing can resume from where it left off.

```python
from process_docs import DocumentProcessor

# First run - starts from beginning
results = processor.process_directory(
    "./documents",
    checkpoint_file=".process_checkpoint.json"
)

# Interrupted? Just run again - resumes automatically
results = processor.process_directory(
    "./documents",
    checkpoint_file=".process_checkpoint.json",
    resume=True  # Default
)

# Start fresh (ignore previous checkpoint)
results = processor.process_directory(
    "./documents",
    checkpoint_file=".process_checkpoint.json",
    resume=False
)
```

Checkpoint file format (JSON):
```json
{
  "completed": ["/path/to/file1.pdf", "/path/to/file2.pdf"],
  "failed": ["/path/to/broken.pdf"],
  "timestamp": "2026-02-28T10:30:00",
  "metadata": {}
}
```

## PDF Extraction Strategy

The `CompositePDFExtractor` automatically selects the best available backend:

1. **Docling** (priority: 100) - Best quality, OCR, tables
2. **PyMuPDF** (priority: 75) - Fast, good for OCR base
3. **pdfplumber** (priority: 50) - Lightweight, good tables
4. **OCR** (fallback) - For scanned documents

If extraction confidence is low (< 0.5), OCR is automatically attempted.

```python
from process_docs.extractors import CompositePDFExtractor

# Custom configuration
extractor = CompositePDFExtractor(
    min_confidence=0.5,           # Threshold for OCR fallback
    enable_ocr_fallback=True,     # Enable OCR retry
    preferred_order=["docling", "pdfplumber", "pymupdf"]  # Extraction order
)

result = extractor.extract("document.pdf")
print(f"Method: {result.method}, Confidence: {result.confidence}")
```

## Error Handling

```python
from process_docs import DocumentProcessor

processor = DocumentProcessor()

# Process single file
result = processor.process("document.pdf")

if not result.success:
    print(f"Failed: {result.error}")
else:
    print(f"Success! Extracted {len(result.document.content)} characters")

# Batch processing - failures are tracked
results = processor.process_directory("./documents")
for error in results.errors:
    print(f"Failed: {error['file']} - {error['error']}")
```

## Integration Examples

### With local-knowledge-base

```python
# Replace custom parsing with process-docs
from process_docs import DocumentProcessor
from local_knowledge_base import DocumentKnowledgeBase

processor = DocumentProcessor()
kb = DocumentKnowledgeBase()

# Process and import
result = processor.process("document.pdf")
if result.success:
    kb.add_document(result.document)
```

### With legal-ops-cn

```python
# Use process-docs for document extraction
from process_docs import DocumentProcessor
from legal_ops_cn.scripts.utils import KimiClient

processor = DocumentProcessor()

# Extract document
result = processor.process("legal_document.pdf")
content = result.document.content

# Use Kimi for analysis
kimi = KimiClient(api_key="...")
analysis = kimi.chat_completion([
    {"role": "user", "content": f"Analyze this document:\n{content[:4000]}"}
])
```

## Migration from Existing Skills

### From local-knowledge-base

**Before:**
```python
from src.parsing.docling_parser import DoclingParser

parser = DoclingParser()
doc = parser.parse("file.pdf")
```

**After:**
```python
from process_docs import DocumentProcessor

processor = DocumentProcessor()
result = processor.process("file.pdf")
doc = result.document
```

### From legal_digital_factory

**Before:**
```python
from legal_factory import DocumentExtractor

extractor = DocumentExtractor()
content = extractor.extract("file.pdf")
```

**After:**
```python
from process_docs import DocumentProcessor

processor = DocumentProcessor()
result = processor.process("file.pdf")
content = result.document.content
```

### From legal-ops-cn

**Before:**
```python
from scripts.ocr_processor import OCRProcessor

ocr = OCRProcessor()
text = ocr.extract_text_from_pdf("scanned.pdf")
```

**After:**
```python
from process_docs import DocumentProcessor
from process_docs.extractors import CompositePDFExtractor

# Enable OCR fallback
processor = DocumentProcessor()
result = processor.process("scanned.pdf")
text = result.document.content
```

## Performance Tips

1. **Use appropriate backend**: Docling is best quality but slowest; pdfplumber is fastest for simple PDFs
2. **Checkpoint for large batches**: Always use checkpoint_file for > 100 files
3. **Filter by extension**: Use `extensions=[".pdf"]` instead of processing all files
4. **Disable OCR if not needed**: `ProcessorConfig(enable_ocr=False)` for faster processing
5. **Large file warnings**: Set `max_file_size_mb` to get warnings about memory-heavy files

## Troubleshooting

### ImportError: No module named 'docling'
```bash
pip install docling
# OR use alternative backend
pip install pdfplumber
```

### Chinese characters not displaying on Windows
```python
from process_docs.utils import ChinesePathHandler
ChinesePathHandler.fix_windows_encoding()
```

### Path too long on Windows
```python
from process_docs.utils import PathSanitizer
safe_path = PathSanitizer.safe_path(r"C:\very\long\path\...")
```

### OCR not working
```bash
# Install tesseract
# Windows: https://github.com/UB-Mannheim/tesseract/wiki
# macOS: brew install tesseract tesseract-lang
# Ubuntu: apt-get install tesseract-ocr tesseract-ocr-chi-sim

pip install pytesseract pdf2image pillow
```

## Dependencies

### Required
- python-docx: Word document processing
- python-pptx: PowerPoint processing

### Recommended (at least one)
- docling: Best PDF extraction with OCR
- pdfplumber: Lightweight PDF extraction
- pymupdf: Fast PDF extraction

### Optional
- pytesseract: OCR support
- pdf2image: Convert PDF pages to images for OCR
- pillow: Image processing
- tqdm: Progress bars

## File Locations

- Main API: `src/processor.py`
- Core models: `src/core/`
- Extractors: `src/extractors/`
- Processing: `src/processing/`
- Utilities: `src/utils/`
