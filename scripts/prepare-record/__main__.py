"""Ulaz: python scripts/prepare-record <esej.md> [opcije]."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from prepare import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
