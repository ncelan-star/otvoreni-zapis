import hashlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock
from contextlib import redirect_stdout, redirect_stderr

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import prepare  # noqa: E402

MD = "# Drugi esej\n\nTekst eseja.\n".encode("utf-8")
TX = "KwOW73YHzlECgXdWLeKBxoC72Sc5IyipAfj5IFGPa0U"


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

    def tags(self, i=0):
        with open(os.path.join(self.out, "manifest.json"), encoding="utf-8") as f:
            m = json.load(f)
        return m, {t["name"]: t["value"] for t in m["datoteke"][i]["oznake"]}

    def test_default_has_no_new_tags(self):
        self.assertEqual(self.run_tool(self.md, "--out", self.out, "--no-pdf")[0], 0)
        m, tags = self.tags()
        self.assertEqual(list(tags), ["App-Name", "Title", "File-Name", "Author", "ORCID", "SHA-256",
                                      "File-SHA-256", "Series", "Version", "Content-Type"])
        self.assertEqual(tags["Series"], "Filozofija umjetne inteligencije")
        self.assertNotIn("jezik", m)
        self.assertNotIn("prethodni_tx_id", m)

    def test_english_and_previous_tx(self):
        code, _, err = self.run_tool(self.md, "--out", self.out, "--no-pdf", "--lang", "en",
                                     "--previous", "a" * 64, "--previous-tx", TX)
        self.assertEqual(code, 0, err)
        m, tags = self.tags()
        self.assertEqual(tags["Language"], "en")
        self.assertEqual(tags["Previous-TX-ID"], TX)
        self.assertEqual(tags["Previous-SHA-256"], "a" * 64)
        self.assertEqual(tags["Series"], "Philosophy of Artificial Intelligence")
        self.assertEqual((m["jezik"], m["prethodni_tx_id"]), ("en", TX))

    def test_explicit_croatian_and_series(self):
        self.assertEqual(self.run_tool(self.md, "--out", self.out, "--no-pdf", "--lang", "hr",
                                       "--series", "Druga serija")[0], 0)
        _, tags = self.tags()
        self.assertEqual((tags["Language"], tags["Series"]), ("hr", "Druga serija"))

    def test_bad_previous_tx(self):
        for bad in ("abc", TX + "x", TX[:-1] + "!"):
            self.assertEqual(self.run_tool(self.md, "--out", self.out, "--previous-tx", bad)[0], 1)
        self.assertFalse(os.path.exists(self.out))

    def test_unknown_language(self):
        with self.assertRaises(SystemExit):
            self.run_tool(self.md, "--out", self.out, "--lang", "de")

    def pdf_command(self, *extra):
        """Zaglavlje PDF-a i argumenti pandoca, bez potrebe za instaliranim alatima."""
        calls = []

        def fake_run(cmd, **_):
            calls.append(cmd)
            with open(cmd[cmd.index("-o") + 1], "wb") as f:
                f.write(b"%PDF-")
            return mock.Mock(returncode=0, stderr=b"")

        with mock.patch.object(prepare, "pdf_tools", return_value=("pandoc", "weasyprint")), \
                mock.patch.object(prepare.subprocess, "run", fake_run):
            self.assertEqual(self.run_tool(self.md, "--out", self.out, *extra)[0], 0)
        with open(os.path.join(self.out, "pdf-zaglavlje.html"), encoding="utf-8") as f:
            return f.read(), calls[0]

    def test_pdf_header_croatian_by_default(self):
        header, cmd = self.pdf_command()
        self.assertIn("lang=hr", cmd)
        self.assertIn("Filozofija umjetne inteligencije · verzija 0.1", header)
        self.assertIn("SHA-256 izvornog Markdowna: ", header)

    def test_pdf_header_english(self):
        header, cmd = self.pdf_command("--lang", "en")
        self.assertIn("lang=en", cmd)
        self.assertIn("Philosophy of Artificial Intelligence · version 0.1", header)
        self.assertIn("SHA-256 of the source Markdown: ", header)
        self.assertNotIn("verzija", header)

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
