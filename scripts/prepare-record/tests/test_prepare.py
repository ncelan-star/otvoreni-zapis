import hashlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import prepare  # noqa: E402

MD = "# Drugi esej\n\nTekst eseja.\n".encode("utf-8")


class Prepare(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="oz-prep-")
        self.md = os.path.join(self.dir, "drugi-esej.md")
        with open(self.md, "wb") as f:
            f.write(MD)
        self.out = os.path.join(self.dir, "izlaz")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def run_tool(self, *args):
        o, e = io.StringIO(), io.StringIO()
        with redirect_stdout(o), redirect_stderr(e):
            code = prepare.main(list(args))
        return code, o.getvalue(), e.getvalue()

    def test_dry_run_tags_and_hash(self):
        code, out, _ = self.run_tool(self.md, "--out", self.out, "--no-pdf", "--source", "https://example.org/x")
        self.assertEqual(code, 0)
        m = json.load(open(os.path.join(self.out, "manifest.json"), encoding="utf-8"))
        h = hashlib.sha256(MD).hexdigest()
        self.assertEqual(m["datoteke"][0]["sha256"], h)
        tags = {t["name"]: t["value"] for t in m["datoteke"][0]["oznake"]}
        self.assertEqual(tags["Title"], "Drugi esej")
        self.assertEqual(tags["File-Name"], "drugi-esej.md")
        self.assertEqual(tags["SHA-256"], h)
        self.assertEqual(tags["ORCID"], "0009-0001-6517-5376")
        self.assertEqual(tags["Content-Type"], "text/markdown; charset=utf-8")
        self.assertIn("Upload nije izvršen", out)

    def test_refuses_to_overwrite(self):
        self.assertEqual(self.run_tool(self.md, "--out", self.out, "--no-pdf")[0], 0)
        code, _, err = self.run_tool(self.md, "--out", self.out, "--no-pdf")
        self.assertEqual(code, 1)
        self.assertIn("ne prepisuje", err)

    def test_execute_is_disabled(self):
        code, _, err = self.run_tool(self.md, "--execute")
        self.assertEqual(code, 3)
        self.assertIn("onemogućen", err)
        self.assertFalse(os.path.exists(self.out))

    def test_source_unchanged(self):
        self.run_tool(self.md, "--out", self.out, "--no-pdf")
        with open(self.md, "rb") as f:
            self.assertEqual(f.read(), MD)

    def test_bad_previous_hash(self):
        self.assertEqual(self.run_tool(self.md, "--out", self.out, "--previous", "abc")[0], 1)

    @unittest.skipUnless(shutil.which("pandoc") and shutil.which("weasyprint"), "pandoc/weasyprint nisu instalirani")
    def test_pdf_a4_with_hash(self):
        code, out, _ = self.run_tool(self.md, "--out", self.out)
        self.assertEqual(code, 0, out)
        pdf = open(os.path.join(self.out, "drugi-esej.pdf"), "rb").read()
        self.assertTrue(pdf.startswith(b"%PDF-"))
        css = open(os.path.join(self.out, "pdf.css"), encoding="utf-8").read()
        self.assertIn("size: A4", css)
        self.assertIn(hashlib.sha256(MD).hexdigest(), css)
        self.assertIn("0009-0001-6517-5376", css)
        m = json.load(open(os.path.join(self.out, "manifest.json"), encoding="utf-8"))
        self.assertEqual(m["datoteke"][1]["oznake"][-1]["value"], "application/pdf")
