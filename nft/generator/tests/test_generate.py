import base64
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import generate as g  # noqa: E402


class HashTests(unittest.TestCase):
    def test_archived_hashes_match(self):
        self.assertEqual(g.check_hashes(), [])

    def test_mismatch_detected(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "slijepa-proba.md").write_text("drugačiji sadržaj")
            errors = g.check_hashes(d)
            self.assertEqual(len(errors), 2)


class MetadataTests(unittest.TestCase):
    def test_required_fields(self):
        m = g.metadata(7, 100)
        self.assertEqual(m["title"], "Slijepa proba: Turing, Wittgenstein i granica testa")
        self.assertEqual(m["arweave"], "ar://KwOW73YHzlECgXdWLeKBxoC72Sc5IyipAfj5IFGPa0U")
        self.assertTrue(m["arweave_gateway"].startswith("https://"))
        self.assertEqual(m["sha256_markdown"], "0712aaaaada2fc273090528b8ab9c749737d51129dfe61ceabe03f232ff9bc68")
        self.assertEqual(m["sha256_pdf"], "e399f3c6baa08432eb60bdc8ba68e0858001f7a8a0f7b1c7b33ecc648241f176")
        self.assertEqual(m["orcid"], "https://orcid.org/0009-0001-6517-5376")
        self.assertEqual(m["edition"], "Primjerak 7 od 100")

    def test_out_of_range(self):
        for n in (0, 101):
            with self.assertRaises(ValueError):
                g.metadata(n, 100)

    def test_svg_contains_title_and_number(self):
        s = g.svg(7, 100)
        self.assertIn("Slijepa proba", s)
        self.assertIn("Turing, Wittgenstein i granica testa", s)
        self.assertIn("Primjerak 7 od 100", s)
        self.assertIn("Nikola Čelan", s)
        self.assertIn("AUTORSKI PRIMJERAK", s)
        img = g.metadata(7, 100)["image"].split(",", 1)[1]
        self.assertEqual(base64.b64decode(img).decode(), s)

    def test_generate_writes_valid_json(self):
        with tempfile.TemporaryDirectory() as d:
            g.generate(d, 3, 100)
            for n in (1, 2, 3):
                m = json.loads(Path(d, f"{n}.json").read_text(encoding="utf-8"))
                self.assertEqual(m["edition"], f"Primjerak {n} od 100")
                self.assertIn(f"Primjerak {n} od 100", Path(d, "images", f"{n}.svg").read_text(encoding="utf-8"))
            self.assertFalse(Path(d, "4.json").exists())

    def test_committed_example_is_current(self):
        d = Path(__file__).resolve().parents[2] / "metadata"
        self.assertEqual(json.loads((d / "1.json").read_text(encoding="utf-8")), g.metadata(1, 100))
        self.assertEqual((d / "images" / "1.svg").read_text(encoding="utf-8").strip(), g.svg(1, 100))


if __name__ == "__main__":
    unittest.main()
