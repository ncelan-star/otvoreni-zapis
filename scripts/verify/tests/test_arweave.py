import hashlib
import json
import unittest

from helpers import TempRepo, run
from ozverify import records
from ozverify.arweave import NetError, Client

ESSAY_TITLE = "Slijepa proba: Turing, Wittgenstein i granica testa"
OWNER = "0x831138D7Cf1a85E318acD2346FEe2242b34bbCe5"


class FakeGateway:
    """Lažni gateway sastavljen iz lokalnih datoteka privremene kopije."""

    def __init__(self, repo):
        self.repo = repo
        text = repo.read("ARWEAVE.md").decode("utf-8")
        self.entries = records.parse_table(text)
        self.nodes = {}
        self.content = {}
        self.status = {}
        self.calls = []
        self.fail = False
        for e in self.entries:
            ct = "application/pdf" if e.name.endswith(".pdf") else "text/markdown; charset=utf-8"
            title = ESSAY_TITLE if e.name.startswith("slijepa-proba") else "Otvoreni zapis — " + e.name
            tags = {"Content-Type": ct, "App-Name": "OtvoreniZapis", "Title": title, "File-Name": e.name,
                    "Author": "Nikola Čelan", "ORCID": "0009-0001-6517-5376",
                    "SHA-256": "0712aaaaada2fc273090528b8ab9c749737d51129dfe61ceabe03f232ff9bc68",
                    "File-SHA-256": e.sha256,
                    "Source": "https://nikolacelan.substack.com/p/slijepa-proba-turing-wittgenstein",
                    "Series": "Filozofija umjetne inteligencije", "Version": "0.1"}
            self.nodes[e.tx_id] = {"id": e.tx_id, "owner": {"address": OWNER}, "block": {"height": 2071237},
                                   "tags": [{"name": k, "value": v} for k, v in tags.items()]}
            self.content[e.tx_id] = repo.read(e.name)
            self.status[e.tx_id] = 404

    def __call__(self, method, url, body, headers):
        self.calls.append(url)
        if self.fail:
            raise NetError("veza odbijena")
        if url.endswith("/graphql"):
            ids = json.loads(body)["variables"]["ids"]
            edges = [{"node": self.nodes[i]} for i in ids if i in self.nodes]
            return 200, json.dumps({"data": {"transactions": {"edges": edges}}}).encode()
        tail = url.split("arweave.net/")[1]
        if tail.startswith("tx/"):
            tx = tail.split("/")[1]
            st = self.status.get(tx, 404)
            if st == 200:
                return 200, json.dumps({"block_height": 2071237, "number_of_confirmations": 900}).encode()
            return st, b"Not Found"
        if tail in self.content:
            return 200, self.content[tail]
        return 404, b""

    def set_tag(self, name, tag, value):
        e = [x for x in self.entries if x.name == name][0]
        for t in self.nodes[e.tx_id]["tags"]:
            if t["name"] == tag:
                t["value"] = value

    def tx(self, name):
        return [x for x in self.entries if x.name == name][0].tx_id


class ArweaveChecks(unittest.TestCase):
    def setUp(self):
        self.repo = TempRepo()
        self.gw = FakeGateway(self.repo)

    def tearDown(self):
        self.repo.cleanup()

    def verify(self, *extra):
        code, out = run(["--root", self.repo.dir, "--no-history", "--json", "--retries", "2", "--backoff", "0", *extra], self.gw)
        return code, json.loads(out)

    def aw(self, data, status=None):
        return [r for r in data["provjere"] if r["group"] == "arweave" and (status is None or r["status"] == status)]

    def test_all_good(self):
        code, data = self.verify()
        self.assertEqual(code, 0, self.aw(data, "PAD"))
        self.assertTrue(data["arweave_provjeren"])
        self.assertFalse(self.aw(data, "PAD"))

    def test_changed_content_fails(self):
        tx = self.gw.tx("slijepa-proba.pdf")
        self.gw.content[tx] = self.gw.content[tx][:-1] + b"X"
        code, data = self.verify()
        self.assertEqual(code, 1)
        self.assertTrue(any(r["subject"] == "slijepa-proba.pdf" and "preuzetog" in r["check"] for r in self.aw(data, "PAD")))

    def test_no_block_and_status_404_fails(self):
        self.gw.nodes[self.gw.tx("slijepa-proba.md")]["block"] = None
        code, data = self.verify()
        self.assertEqual(code, 1)
        self.assertTrue(any("potvrda" in r["check"] for r in self.aw(data, "PAD")))

    def test_no_block_but_status_200_passes(self):
        tx = self.gw.tx("slijepa-proba.md")
        self.gw.nodes[tx]["block"] = None
        self.gw.status[tx] = 200
        code, data = self.verify()
        self.assertEqual(code, 0)
        self.assertTrue(any("/tx/status" in r["check"] for r in self.aw(data, "PROLAZ")))

    def test_missing_transaction_fails(self):
        del self.gw.nodes[self.gw.tx("RECENZIJE.md")]
        code, data = self.verify()
        self.assertEqual(code, 1)

    def test_network_error_never_passes(self):
        self.gw.fail = True
        code, data = self.verify()
        self.assertEqual(code, 1)
        self.assertEqual(data["rezultat"], "NEPROVJERENO")
        self.assertFalse(data["arweave_provjeren"])
        # ograničen broj ponavljanja: 2 pokušaja po zahtjevu
        self.assertEqual(self.gw.calls.count("https://arweave.net/graphql"), 2)

    def test_wrong_file_name_tag_fails(self):
        self.gw.set_tag("PRAVILNIK.md", "File-Name", "pravilnik.md")
        code, data = self.verify()
        self.assertEqual(code, 1)

    def test_wrong_file_sha_tag_fails(self):
        self.gw.set_tag("slijepa-proba.pdf", "File-SHA-256", "0" * 64)
        code, _ = self.verify()
        self.assertEqual(code, 1)

    def test_essay_sha_tag_refers_to_markdown(self):
        self.gw.set_tag("slijepa-proba.pdf", "SHA-256",
                        "e399f3c6baa08432eb60bdc8ba68e0858001f7a8a0f7b1c7b33ecc648241f176")
        code, _ = self.verify()
        self.assertEqual(code, 1)

    def test_wrong_title_fails(self):
        self.gw.set_tag("slijepa-proba.md", "Title", "Drugi naslov")
        code, _ = self.verify()
        self.assertEqual(code, 1)

    def test_retry_then_success(self):
        real = self.gw
        state = {"n": 0}

        def flaky(method, url, body, headers):
            if url.endswith("/graphql") and state["n"] == 0:
                state["n"] += 1
                return 503, b""
            return real(method, url, body, headers)
        c = Client(flaky, retries=2, sleep=lambda s: None)
        self.assertTrue(c.graphql([self.gw.tx("slijepa-proba.md")]))

    def test_offline_says_not_checked(self):
        code, out = run(["--root", self.repo.dir, "--no-history", "--offline"], self.gw)
        self.assertEqual(code, 0)
        self.assertIn("Arweave nije provjeravan", out)
        self.assertFalse(self.gw.calls)


class SecondEssay(ArweaveChecks):
    """Drugi esej provjerava se prema vlastitim oznakama, a prvi i dalje prema svojima."""
    SOURCE = "https://nikolacelan.substack.com/p/drugi-esej"

    def setUp(self):
        self.repo = TempRepo()
        md, pdf = b"# Drugi esej\n\nTekst.\n", b"%PDF-1.7\n% bez objekata\n"
        self.repo.write("drugi-esej.md", md)
        self.repo.write("drugi-esej.pdf", pdf)
        self.md_hash = hashlib.sha256(md).hexdigest()
        rows = "".join(f"\n| `{n}` | {len(d)} B | `{hashlib.sha256(d).hexdigest()}` | `{c * 43}` | x |"
                       for n, d, c in (("drugi-esej.md", md, "b"), ("drugi-esej.pdf", pdf, "c")))
        self.repo.replace("ARWEAVE.md", "\n\n## Oznake", rows + "\n\n## Oznake")
        cat = json.loads(self.repo.read("site/src/zapisi.json"))
        cat["zapisi"].append({"slug": "drugi-esej", "serija": "filozofija-ai", "redni_broj": 2, "naslov": "Drugi esej",
                              "markdown": "drugi-esej.md", "pdf": "drugi-esej.pdf", "autor": "Nikola Čelan",
                              "orcid": "0009-0001-6517-5376", "datum": "2027-01-31", "izvornik": self.SOURCE})
        self.repo.write("site/src/zapisi.json", json.dumps(cat))
        self.gw = FakeGateway(self.repo)
        for n in ("drugi-esej.md", "drugi-esej.pdf"):
            self.gw.set_tag(n, "SHA-256", self.md_hash)
            self.gw.set_tag(n, "Source", self.SOURCE)
            self.gw.set_tag(n, "Title", "Drugi esej")

    def test_first_essay_tags_on_second_essay_fail(self):
        first = "0712aaaaada2fc273090528b8ab9c749737d51129dfe61ceabe03f232ff9bc68"
        for tag, wrong, right in (("SHA-256", first, self.md_hash),
                                  ("Source", "https://example.org/", self.SOURCE),
                                  ("Title", ESSAY_TITLE, "Drugi esej")):
            self.gw.set_tag("drugi-esej.pdf", tag, wrong)
            code, data = self.verify()
            self.assertEqual(code, 1, tag)
            self.assertEqual([r["subject"] for r in self.aw(data, "PAD")], ["drugi-esej.pdf"])
            self.gw.set_tag("drugi-esej.pdf", tag, right)

    def test_record_outside_catalog_is_unchecked(self):
        cat = json.loads(self.repo.read("site/src/zapisi.json"))
        cat["zapisi"].pop()
        self.repo.write("site/src/zapisi.json", json.dumps(cat))
        code, data = self.verify()
        self.assertEqual((code, data["rezultat"]), (1, "NEPROVJERENO"))
