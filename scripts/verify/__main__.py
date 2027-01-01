"""Ulaz: python scripts/verify [opcije]. Alat samo čita podatke."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ozverify.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
