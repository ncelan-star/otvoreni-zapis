import json
import os
import unittest

from helpers import TempRepo, run, digest_originals


def statuses(output):
    data = json.loads(output)
    return data, [(r["subject"], r["check"], r["status"]) for r in data["provjere"]]


class LocalChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = digest_originals()

    @classmethod
    def tearDownClass(cls):
        # Izvorne datoteke moraju ostati nepromijenjene bajt po bajt
        assert digest_originals() == cls.before, "izvorne datoteke su promijenjene"

    def setUp(self):
        self.repo = TempRepo()

    def tearDown(self):
        self.repo.cleanup()

    def verify(self, *extra):
        return run(["--root", self.repo.dir, "--no-history", "--offline", "--json", *extra])

    def assertFailed(self, code, out, subject):
        data, st = statuses(out)
        self.assertEqual(code, 1)
        self.assertEqual(data["rezultat"], "PAD")
        self.assertTrue(any(s == subject and x == "PAD" for s, _, x in st), st)

    def test_clean_copy_passes(self):
        code, out = self.verify()
        data, st = statuses(out)
        self.assertEqual(code, 0, out)
        self.assertNotIn("PAD", [x for _, _, x in st])

    def test_one_byte_in_markdown_fails(self):
        self.repo.flip_byte("slijepa-proba.md")
        self.assertFailed(*self.verify(), "slijepa-proba.md")

    def test_one_byte_in_pdf_fails(self):
        self.repo.flip_byte("slijepa-proba.pdf", offset=100000)
        self.assertFailed(*self.verify(), "slijepa-proba.pdf")

    def test_wrong_page_count_fails(self):
        self.repo.replace("ARWEAVE.md", "(149.894 B / 146,38 KiB)", "(149.894 B / 146,38 KiB, 9 stranica)")
        code, out = self.verify()
        self.assertFailed(code, out, "slijepa-proba.pdf")
        self.assertIn("broj stranica", out)

    def test_correct_page_count_passes(self):
        self.repo.replace("ARWEAVE.md", "(149.894 B / 146,38 KiB)", "(149.894 B / 146,38 KiB, 7 stranica)")
        code, out = self.verify()
        self.assertEqual(code, 0, out)

    def test_wrong_size_fails(self):
        self.repo.replace("ARWEAVE.md", "| 19.709 B |", "| 19.710 B |")
        self.assertFailed(*self.verify(), "slijepa-proba.md")

    def test_missing_file_fails(self):
        os.remove(self.repo.path("slijepa-proba.pdf"))
        self.assertFailed(*self.verify(), "slijepa-proba.pdf")

    def test_missing_pdf_row_fails(self):
        text = self.repo.read("ARWEAVE.md").decode("utf-8")
        text = "\n".join(l for l in text.splitlines() if not l.startswith("| `slijepa-proba.pdf`")) + "\n"
        self.repo.write("ARWEAVE.md", text)
        self.assertFailed(*self.verify(), "slijepa-proba.pdf")

    def test_wrong_hash_in_reviews_fails(self):
        self.repo.replace("RECENZIJE.md", "SHA-256 (slijepa-proba.md): 0712", "SHA-256 (slijepa-proba.md): 1712")
        self.assertFailed(*self.verify(), "slijepa-proba.md")

    def test_pdf_hash_missing_in_reviews_reported(self):
        code, out = self.verify()
        data, _ = statuses(out)
        hits = [r for r in data["provjere"] if r["subject"] == "slijepa-proba.pdf" and "RECENZIJE" in r["check"]]
        self.assertEqual(hits[0]["actual"], "nije naveden")
        self.assertEqual(code, 0)

    def test_unreadable_pdf_structure_is_unchecked(self):
        self.repo.replace("ARWEAVE.md", "(149.894 B / 146,38 KiB)", "(149.894 B / 146,38 KiB, 7 stranica)")
        self.repo.write("slijepa-proba.pdf", b"%PDF-1.7\n% bez objekata\n")
        code, out = self.verify()
        self.assertEqual(code, 1)
        self.assertIn("provjera nije izvršena", out)

    def test_warnings_and_strict(self):
        code, out = self.verify()
        self.assertEqual(code, 0)
        self.assertIn("UPOZORENJE", out)  # naslovi i ostaci izvoza
        code, out = self.verify("--strict")
        self.assertEqual(code, 1)

    def test_text_output_in_croatian(self):
        code, out = run(["--root", self.repo.dir, "--no-history", "--offline"])
        self.assertIn("UKUPNI REZULTAT", out)
        self.assertIn("očekivano:", out)


class HistoryChecks(unittest.TestCase):
    def setUp(self):
        self.repo = TempRepo()

    def tearDown(self):
        self.repo.cleanup()

    def test_no_git_is_warning(self):
        code, out = run(["--root", self.repo.dir, "--json", "--offline"])
        self.assertIn("Git povijest", out)
        self.assertEqual(code, 0)

    def test_old_commit_difference_is_warning_with_commit(self):
        current = self.repo.read("ARWEAVE.md")
        self.repo.git("init", "-q")
        self.repo.replace("ARWEAVE.md", "(149.894 B / 146,38 KiB)", "(149.894 B / 146,38 KiB, 9 stranica)")
        self.repo.git("add", "-A")
        self.repo.git("commit", "-q", "-m", "stari zapis")
        self.repo.write("ARWEAVE.md", current)
        self.repo.git("commit", "-q", "-am", "ispravak")
        code, out = run(["--root", self.repo.dir, "--json", "--offline"])
        data = json.loads(out)
        warn = [r for r in data["provjere"] if r["group"] == "povijest" and r["status"] == "UPOZORENJE"]
        self.assertTrue(any(r["expected"] == "9" and r["actual"] == "7" and "@" in r["check"] for r in warn), warn)
        self.assertEqual(code, 0)
        code, _ = run(["--root", self.repo.dir, "--json", "--no-history", "--offline"])
        self.assertEqual(code, 0)


class RealRepository(unittest.TestCase):
    def test_current_repository_passes_offline(self):
        from helpers import REPO
        code, out = run(["--root", REPO, "--json", "--offline"])
        self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
