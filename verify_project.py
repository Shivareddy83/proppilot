#!/usr/bin/env python3
"""
Project verification script for PropMental AI Voice Agent.
Uses pathlib.Path for cross-platform (Windows/macOS/Linux) path handling.

Verifies the following files exist and are non-empty:
  - backend/app/api/real_estate.py
  - backend/app/integrations/voice.py
  - backend/app/integrations/whatsapp.py
  - frontend/dist/index.html (built frontend)
  - docker-compose.yml
  - .env.example
"""

from pathlib import Path
import sys

root = Path(__file__).parent
required = {
    "backend/app/api/real_estate.py": root / "backend" / "app" / "api" / "real_estate.py",
    "backend/app/integrations/voice.py": root / "backend" / "app" / "integrations" / "voice.py",
    "backend/app/integrations/whatsapp.py": root / "backend" / "app" / "integrations" / "whatsapp.py",
    "frontend/dist/index.html": root / "frontend" / "dist" / "index.html",
    "docker-compose.yml": root / "docker-compose.yml",
    ".env.example": root / ".env.example",
}


def verify_file(path: Path, label: str) -> bool:
    """Check that a file exists and has non-trivial content."""
    if not path.exists():
        print(f"  [MISSING] {label} ({path})")
        return False
    if path.stat().st_size == 0:
        print(f"  [EMPTY]   {label} ({path})")
        return False
    try:
        path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        print(f"  [BINARY]  {label} ({path}) — not valid UTF-8, but file exists")
        return True
    print(f"  [OK]      {label} ({path})")
    return True


def main():
    print("=" * 60)
    print("PropMental Project Verification")
    print("=" * 60)
    print()

    results = {}
    for label, path in required.items():
        results[label] = verify_file(path, label)

    print()
    all_files_ok = all(results.values())
    missing = [label for label, ok in results.items() if not ok]

    print("SUMMARY:")
    print(f"  Files present and readable: {sum(results.values())}/{len(results)}")
    if missing:
        print(f"  Missing: {missing}")
    if all_files_ok:
        print("  [PASS] All required files present and readable")
    else:
        print("  [FAIL] Some required files are missing or empty")
    print()

    return 0 if all_files_ok else 1


if __name__ == "__main__":
    sys.exit(main())