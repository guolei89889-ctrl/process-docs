#!/usr/bin/env python3
"""
Verify document processing output.

Checks that output files exist and contain reasonable content.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import List, Dict

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils.validators import InputValidator


def verify_file(file_path: Path, min_content_length: int = 10) -> Dict:
    """Verify a single processed file."""
    result = {
        "file": str(file_path),
        "exists": file_path.exists(),
        "is_file": False,
        "size_bytes": 0,
        "content_length": 0,
        "valid": False,
        "error": None,
    }

    if not result["exists"]:
        result["error"] = "File does not exist"
        return result

    result["is_file"] = file_path.is_file()
    if not result["is_file"]:
        result["error"] = "Path is not a file"
        return result

    try:
        result["size_bytes"] = file_path.stat().st_size
        if result["size_bytes"] == 0:
            result["error"] = "File is empty"
            return result

        content = file_path.read_text(encoding="utf-8")
        result["content_length"] = len(content)

        if result["content_length"] < min_content_length:
            result["error"] = f"Content too short ({result['content_length']} chars)"
            return result

        result["valid"] = True

    except Exception as e:
        result["error"] = str(e)

    return result


def verify_directory(directory: Path, pattern: str = "*.md") -> List[Dict]:
    """Verify all files in directory."""
    results = []
    for file_path in directory.rglob(pattern):
        results.append(verify_file(file_path))
    return results


def main():
    parser = argparse.ArgumentParser(description="Verify processing output")
    parser.add_argument("path", type=Path, help="File or directory to verify")
    parser.add_argument("--pattern", default="*.md", help="File pattern for directories")
    parser.add_argument("--min-length", type=int, default=10, help="Minimum content length")
    parser.add_argument("--json", action="store_true", help="Output as JSON")

    args = parser.parse_args()

    if args.path.is_file():
        results = [verify_file(args.path, args.min_length)]
    elif args.path.is_dir():
        results = verify_directory(args.path, args.pattern)
    else:
        print(f"Error: Path not found: {args.path}")
        sys.exit(1)

    # Summarize
    valid = sum(1 for r in results if r["valid"])
    invalid = len(results) - valid

    if args.json:
        print(json.dumps({
            "summary": {"total": len(results), "valid": valid, "invalid": invalid},
            "results": results
        }, indent=2, ensure_ascii=False))
    else:
        print(f"Verification Results:")
        print(f"  Total: {len(results)}")
        print(f"  Valid: {valid}")
        print(f"  Invalid: {invalid}")

        if invalid > 0:
            print("\nInvalid files:")
            for r in results:
                if not r["valid"]:
                    print(f"  {r['file']}: {r['error']}")


if __name__ == "__main__":
    main()
