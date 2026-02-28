#!/usr/bin/env python3
"""
Document conversion tool using process-docs.

Converts documents to Markdown format with optional checkpoint/resume.
"""

import argparse
import sys
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src import DocumentProcessor, ProcessorConfig


def main():
    parser = argparse.ArgumentParser(description="Convert documents to Markdown")
    parser.add_argument("input", type=Path, help="Input file or directory")
    parser.add_argument("-o", "--output", type=Path, help="Output directory")
    parser.add_argument("-c", "--checkpoint", type=str, help="Checkpoint file for resume")
    parser.add_argument("--no-ocr", action="store_true", help="Disable OCR fallback")
    parser.add_argument("--pattern", type=str, help="File pattern (e.g., '*.pdf')")
    parser.add_argument("--extensions", type=str, help="Comma-separated extensions (e.g., '.pdf,.docx')")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")

    args = parser.parse_args()

    # Setup
    config = ProcessorConfig(enable_ocr=not args.no_ocr)
    processor = DocumentProcessor(config)

    output_dir = args.output or Path("converted")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Process
    if args.input.is_file():
        # Single file
        result = processor.process(args.input)
        if result.success:
            output_path = output_dir / f"{args.input.stem}.md"
            output_path.write_text(result.document.content, encoding="utf-8")
            print(f"✓ Converted: {args.input.name} -> {output_path}")
            print(f"  Method: {result.extractor_used}")
            print(f"  Content: {len(result.document.content)} characters")
        else:
            print(f"✗ Failed: {result.error}")
            sys.exit(1)

    elif args.input.is_dir():
        # Directory
        extensions = None
        if args.extensions:
            extensions = [e.strip() for e in args.extensions.split(",")]

        results = processor.process_directory(
            directory=args.input,
            pattern=args.pattern,
            extensions=extensions,
            checkpoint_file=args.checkpoint,
            resume=True,
            show_progress=True,
        )

        print(f"\nResults:")
        print(f"  Total: {results.total}")
        print(f"  Success: {results.success}")
        print(f"  Failed: {results.failed}")
        print(f"  Skipped: {results.skipped}")
        print(f"  Success rate: {results.success_rate:.1f}%")
        print(f"  Duration: {results.duration_seconds:.1f}s")

        if results.errors and args.verbose:
            print("\nErrors:")
            for err in results.errors:
                print(f"  {err['file']}: {err['error']}")

    else:
        print(f"Error: Input not found: {args.input}")
        sys.exit(1)


if __name__ == "__main__":
    main()
