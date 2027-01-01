import json
import unittest

from helpers import TempRepo, run

H = "0712aaaaada2fc273090528b8ab9c749737d51129dfe61ceabe03f232ff9bc68"


def entry(**over):
    d = {"id": 1, "datum": "2027-01-15", "vrsta": "zakonsko_uklanjanje_iz_prikaza",
         "pravna_osnova": "Uredba (EU) 2022/2065, čl. 16", "propis": "DSA", "autor_ili_operater": "Nikola Čelan",
         "zapis_sha256": H, "prethodni_sha256": None, "opseg": "lokalni_prikaz", "opis": "Uklonjeno iz prikaza."}
    d.update(over)
    return d


class Interventions(unittest.TestCase):
    def setUp(self):
        self.repo = TempRepo()

    def tearDown(self):
        self.repo.cleanup()

    def add(self, *docs):
        text = self.repo.read("INTERVENCIJE.md").decode("utf-8").replace("\nNema unosa.\n", "\n")
        for d in docs:
            text += "\n```json\n" + json.dumps(d, ensure_ascii=False, indent=2) + "\n```\n"
        self.repo.write("INTERVENCIJE.md", text)

    def verify(self):
        code, out = run(["--root", self.repo.dir, "--no-history", "--offline", "--json"])
        data = json.loads(out)
        return code, [r for r in data["provjere"] if r["group"] == "intervencije"]

    def test_empty_register_passes(self):
        code, res = self.verify()
        self.assertEqual(code, 0)
        self.assertEqual(res[0]["actual"], "nema unosa")

    def test_example_in_text_block_is_ignored(self):
        code, res = self.verify()
        self.assertEqual(len(res), 1)

    def test_valid_dsa_and_dmca(self):
        self.add(entry(), entry(id=2, propis="DMCA", pravna_osnova="17 U.S.C. § 512(c)"))
        code, res = self.verify()
        self.assertEqual(code, 0, res)

    def test_removal_without_law_fails(self):
        d = entry()
        del d["propis"]
        self.add(d)
        self.assertEqual(self.verify()[0], 1)

    def test_removal_with_global_scope_fails(self):
        self.add(entry(opseg="arweave"))
        self.assertEqual(self.verify()[0], 1)

    def test_missing_legal_basis_fails(self):
        d = entry()
        del d["pravna_osnova"]
        self.add(d)
        self.assertEqual(self.verify()[0], 1)

    def test_unknown_hash_fails(self):
        self.add(entry(zapis_sha256="a" * 64))
        self.assertEqual(self.verify()[0], 1)

    def test_return_requires_earlier_removal(self):
        self.add(entry(vrsta="vracanje_u_prikaz"))
        self.assertEqual(self.verify()[0], 1)

    def test_removal_then_return_passes(self):
        self.add(entry(), entry(id=2, vrsta="vracanje_u_prikaz"))
        self.assertEqual(self.verify()[0], 0)

    def test_id_sequence(self):
        self.add(entry(), entry(id=3))
        self.assertEqual(self.verify()[0], 1)

    def test_missing_file_fails(self):
        import os
        os.remove(self.repo.path("INTERVENCIJE.md"))
        self.assertEqual(self.verify()[0], 1)
