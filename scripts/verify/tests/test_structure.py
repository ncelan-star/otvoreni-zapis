import json
import os
import unittest

from helpers import TempRepo, run

H = "0712aaaaada2fc273090528b8ab9c749737d51129dfe61ceabe03f232ff9bc68"


def eas(**over):
    d = {"format": "eas", "verzija_formata": "0.1", "vrsta": "recenzija", "zapis_sha256": H,
         "potpisnik": {"vrsta": "ljudski", "ime": "Ime Prezime", "orcid": "0000-0002-1825-0097"},
         "eas": {"chain_id": 10, "schema_uid": "0x" + "a" * 64, "uid": "0x" + "b" * 64,
                 "attester": "0x" + "c" * 40, "time": 1798380753}}
    d.update(over)
    return d


def nostr(**over):
    d = {"format": "nostr-nip32", "verzija_formata": "0.1", "vrsta": "prigovor", "zapis_sha256": H,
         "event": {"id": "1" * 64, "pubkey": "2" * 64, "created_at": 1798380753, "kind": 1985,
                   "tags": [["L", "org.otvorenizapis"], ["l", "prigovor", "org.otvorenizapis"], ["x", H]],
                   "content": "Prigovor", "sig": "3" * 128}}
    d.update(over)
    return d


class Base(unittest.TestCase):
    def setUp(self):
        self.repo = TempRepo()

    def tearDown(self):
        self.repo.cleanup()

    def verify(self):
        code, out = run(["--root", self.repo.dir, "--no-history", "--offline", "--json"])
        return code, json.loads(out)

    def group(self, data, g, status=None):
        return [r for r in data["provjere"] if r["group"] == g and (status is None or r["status"] == status)]


class Structure(Base):
    def test_current_reviews_are_machine(self):
        code, data = self.verify()
        kinds = [r["actual"] for r in self.group(data, "struktura") if r["check"] == "vrsta recenzije"]
        self.assertEqual(kinds, ["strojna", "strojna", "strojna"])
        self.assertFalse(self.group(data, "struktura", "PAD"))
        notes = [r for r in self.group(data, "struktura") if r["check"] == "kriptografski potpis"]
        self.assertTrue(all(r["status"] == "NEPROVJERENO" for r in notes))

    def test_first_review_header_required(self):
        self.repo.replace("RECENZIJE.md", "## Recenzija 1 — Rio (operator: Nikola Čelan, model Muse Spark, 27. prosinca 2026.)",
                          "## Recenzija 1 — Rio")
        code, data = self.verify()
        self.assertEqual(code, 1)

    def test_list_field_missing_fails(self):
        self.repo.replace("RECENZIJE.md", "- **Model:** Grok Bot\n", "")
        code, _ = self.verify()
        self.assertEqual(code, 1)

    def test_wrong_review_hash_fails(self):
        self.repo.replace("RECENZIJE.md", "- **Hash zapisa (SHA-256):** `0712", "- **Hash zapisa (SHA-256):** `1712")
        code, _ = self.verify()
        self.assertEqual(code, 1)

    def write_att(self, name, doc):
        os.makedirs(self.repo.path("atestacije"), exist_ok=True)
        self.repo.write("atestacije/" + name, json.dumps(doc))

    def test_valid_attestations_pass_structure_only(self):
        self.write_att("a.json", eas())
        self.write_att("b.json", nostr())
        code, data = self.verify()
        self.assertEqual(code, 0, self.group(data, "atestacije", "PAD"))
        sig = [r for r in self.group(data, "atestacije") if r["check"] == "kriptografski potpis"]
        self.assertEqual(len(sig), 2)
        self.assertTrue(all(r["status"] == "NEPROVJERENO" for r in sig))

    def test_bad_eas_fails(self):
        d = eas()
        d["eas"]["uid"] = "0x123"
        self.write_att("a.json", d)
        self.assertEqual(self.verify()[0], 1)

    def test_unknown_hash_fails(self):
        self.write_att("a.json", eas(zapis_sha256="f" * 64))
        self.assertEqual(self.verify()[0], 1)

    def test_nostr_missing_x_tag_fails(self):
        d = nostr()
        d["event"]["tags"] = [["L", "org.otvorenizapis"], ["l", "prigovor", "org.otvorenizapis"], ["e", "1" * 64]]
        self.write_att("b.json", d)
        self.assertEqual(self.verify()[0], 1)

    def test_invalid_json_fails(self):
        os.makedirs(self.repo.path("atestacije"), exist_ok=True)
        self.repo.write("atestacije/x.json", "{")
        self.assertEqual(self.verify()[0], 1)


class NewReviews(Base):
    NAME = "RECENZIJE-slijepa-proba.md"

    def add(self, number=4, fields=None, heading=None):
        fields = fields or {"ORCID": "0000-0002-1825-0097", "Datum": "2027-01-05", "Hash zapisa (SHA-256)": "`" + H + "`"}
        text = self.repo.read(self.NAME).decode("utf-8")
        text += "\n" + (heading or f"## Recenzija {number} — Ime Prezime") + "\n"
        text += "".join(f"- **{k}:** {v}\n" for k, v in fields.items()) + "\nTekst recenzije.\n"
        self.repo.write(self.NAME, text)

    def test_human_review_passes(self):
        self.add()
        code, data = self.verify()
        self.assertEqual(code, 0, self.group(data, "struktura", "PAD"))
        self.assertIn("ljudska", [r["actual"] for r in self.group(data, "struktura") if r["check"] == "vrsta recenzije"])

    def test_numbering_continues(self):
        self.add(number=1)
        self.assertEqual(self.verify()[0], 1)

    def test_wrong_hash_fails(self):
        self.add(fields={"ORCID": "0000-0002-1825-0097", "Datum": "2027-01-05", "Hash zapisa (SHA-256)": "0" * 64})
        self.assertEqual(self.verify()[0], 1)

    def test_malformed_heading_is_not_silently_skipped(self):
        self.add(heading="## Recenzija 4 - Ime Prezime")
        self.assertEqual(self.verify()[0], 1)

    def test_file_outside_catalog_fails(self):
        self.repo.write("RECENZIJE-zaboravljena.md", self.repo.read(self.NAME))
        self.assertEqual(self.verify()[0], 1)


class Immutability(unittest.TestCase):
    def setUp(self):
        self.repo = TempRepo()
        self.repo.git("init", "-q")
        self.repo.git("add", "-A")
        self.repo.git("commit", "-q", "-m", "osnova")
        self.repo.git("tag", "osnova")

    def tearDown(self):
        self.repo.cleanup()

    def check(self):
        code, out = run(["--root", self.repo.dir, "--no-history", "--offline", "--json",
                         "--immutability-base", "osnova"])
        data = json.loads(out)
        return code, [r for r in data["provjere"] if r["group"] == "nepromjenjivost"]

    def commit(self, msg="izmjena"):
        self.repo.git("add", "-A")
        self.repo.git("commit", "-q", "-m", msg)

    def test_unchanged_passes(self):
        self.repo.write("NOVO.md", "nova datoteka\n")
        self.commit()
        code, res = self.check()
        self.assertEqual(code, 0)
        self.assertFalse([r for r in res if r["status"] == "PAD"])

    def test_modification_fails(self):
        self.repo.replace("PRAVILNIK.md", "v0.1", "v0.2")
        self.commit()
        code, res = self.check()
        self.assertTrue(any(r["subject"] == "PRAVILNIK.md" and r["status"] == "PAD" for r in res))

    def test_deletion_fails(self):
        self.repo.git("rm", "-q", "RECENZIJE.md")
        self.commit()
        code, res = self.check()
        self.assertTrue(any(r["check"] == "brisanje" and r["status"] == "PAD" for r in res))

    def test_rename_fails(self):
        self.repo.git("mv", "slijepa-proba.pdf", "esej.pdf")
        self.commit()
        code, res = self.check()
        self.assertTrue(any(r["check"] == "preimenovanje" and r["status"] == "PAD" for r in res))

    def test_register_append_passes_and_row_removal_fails(self):
        self.repo.replace("ARWEAVE.md", "\n\n## Oznake", "\n| `novi.md` | 1 B | `" + "a" * 64 + "` | `" + "b" * 43 + "` | x |\n\n## Oznake")
        self.commit()
        _, res = self.check()
        self.assertTrue(any(r["subject"] == "ARWEAVE.md" and r["status"] == "PROLAZ" for r in res))
        text = self.repo.read("ARWEAVE.md").decode()
        self.repo.write("ARWEAVE.md", "\n".join(l for l in text.splitlines() if "PRAVILNIK.md" not in l or "|" not in l))
        self.commit()
        _, res = self.check()
        self.assertTrue(any(r["subject"] == "ARWEAVE.md" and r["status"] == "PAD" for r in res))

    def add_entry(self, **over):
        d = {"id": 1, "datum": "2027-01-15", "vrsta": "zakonsko_uklanjanje_iz_prikaza", "pravna_osnova": "DSA, čl. 16",
             "propis": "DSA", "autor_ili_operater": "Nikola Čelan", "zapis_sha256": H, "prethodni_sha256": None,
             "opseg": "lokalni_prikaz", "opis": "Prvi unos."}
        d.update(over)
        text = self.repo.read("INTERVENCIJE.md").decode("utf-8").replace("\nNema unosa.\n", "\n")
        self.repo.write("INTERVENCIJE.md", text + "\n```json\n" + json.dumps(d, ensure_ascii=False) + "\n```\n")

    def failed(self, subject):
        code, res = self.check()
        return code == 1 and any(r["subject"] == subject and r["status"] == "PAD" for r in res)

    def test_intervention_append_passes(self):
        self.add_entry()
        self.commit()
        self.assertEqual(self.check()[0], 0)
        self.repo.git("tag", "-f", "osnova")
        self.add_entry(id=2, vrsta="vracanje_u_prikaz")
        self.commit()
        self.assertEqual(self.check()[0], 0)

    def test_intervention_edit_delete_and_reorder_fail(self):
        empty = self.repo.read("INTERVENCIJE.md")
        self.add_entry()
        self.add_entry(id=2, opis="Drugi unos.")
        self.commit()
        self.repo.git("tag", "-f", "osnova")
        full = self.repo.read("INTERVENCIJE.md").decode("utf-8")
        self.repo.replace("INTERVENCIJE.md", "Prvi unos.", "Prepravljeno.")
        self.commit()
        self.assertTrue(self.failed("INTERVENCIJE.md"))
        self.repo.write("INTERVENCIJE.md", empty)
        self.commit()
        self.assertTrue(self.failed("INTERVENCIJE.md"))
        head, a, b = full.split("```json\n")
        self.repo.write("INTERVENCIJE.md", head + "```json\n" + b + "```json\n" + a)
        self.commit()
        self.assertTrue(self.failed("INTERVENCIJE.md"))

    def test_new_reviews_file_is_append_only(self):
        name = "RECENZIJE-slijepa-proba.md"
        original = self.repo.read(name)
        self.repo.write(name, original + b"\nDodano na kraj.\n")
        self.commit()
        self.assertEqual(self.check()[0], 0)
        self.repo.git("tag", "-f", "osnova")
        self.repo.write(name, original)
        self.commit()
        self.assertTrue(self.failed(name))
        self.repo.git("rm", "-q", name)
        self.commit()
        self.assertTrue(self.failed(name))

    def test_new_version_reference(self):
        self.repo.write("slijepa-proba-v02.md", "# v0.2\n\nPrethodni SHA-256: " + H + "\n")
        self.commit()
        code, res = self.check()
        self.assertTrue(any(r["check"] == "referenca na prethodni hash" and r["status"] == "PROLAZ" for r in res))
        self.repo.write("prijevod.md", "Prethodni SHA-256: " + "e" * 64 + "\n")
        self.commit()
        code, res = self.check()
        self.assertTrue(any(r["subject"] == "prijevod.md" and r["status"] == "PAD" for r in res))

    def test_english_version_reference(self):
        self.repo.write("prijevod-en.md", "# Translation\n\nPrevious SHA-256: " + H + "\n")
        self.commit()
        code, res = self.check()
        self.assertTrue(any(r["subject"] == "prijevod-en.md" and r["check"] == "referenca na prethodni hash"
                            and r["status"] == "PROLAZ" for r in res))
        self.repo.write("prijevod-en-2.md", "Previous SHA-256: `" + "e" * 64 + "`\n")
        self.commit()
        code, res = self.check()
        self.assertEqual(code, 1)
        self.assertTrue(any(r["subject"] == "prijevod-en-2.md" and r["status"] == "PAD" for r in res))

    def test_missing_base_is_unchecked(self):
        code, out = run(["--root", self.repo.dir, "--no-history", "--offline", "--immutability-base", "nepostoji"])
        self.assertEqual(code, 1)
        self.assertIn("NEPROVJERENO", out)
