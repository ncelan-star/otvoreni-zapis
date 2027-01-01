import os
import subprocess
import sys
import unittest

from helpers import REPO, TempRepo


class Entry(unittest.TestCase):
    def test_root_entry_passes_exit_code(self):
        repo = TempRepo()
        try:
            repo.flip_byte("slijepa-proba.md")
            for cmd in ([sys.executable, os.path.join(REPO, "provjeri.py")],
                        [sys.executable, os.path.join(REPO, "scripts", "verify")]):
                p = subprocess.run(cmd + ["--root", repo.dir, "--no-history", "--offline"],
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                self.assertEqual(p.returncode, 1, p.stderr)
                self.assertIn("UKUPNI REZULTAT: PAD", p.stdout.decode("utf-8"))
        finally:
            repo.cleanup()
