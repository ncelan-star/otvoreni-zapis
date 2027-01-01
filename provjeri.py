#!/usr/bin/env python3
"""Tanki ulaz: prosljeđuje argumente i izlazni kod alatu scripts/verify."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
VERIFY = os.path.join(HERE, "scripts", "verify")

if __name__ == "__main__":
    sys.argv = [VERIFY] + sys.argv[1:]
    sys.path.insert(0, VERIFY)
    from ozverify.cli import main
    sys.exit(main())
