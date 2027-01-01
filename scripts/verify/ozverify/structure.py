"""Struktura RECENZIJE.md i atestacija (EAS, Nostr NIP-32).

Provjerava se samo struktura i povezanost s hashom zapisa. Kriptografski potpisi
atestacija u ovoj verziji nisu provjereni i rezultat to izričito navodi.
"""
import json
import os
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from . import records
from .jsonschema_lite import validate
from .local import Context, RECENZIJE
from .model import Result, PROLAZ, PAD, UPOZORENJE, NEPROVJERENO
from .util import read_text

SCHEMA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "schemas")
ATTESTATION_DIR = "atestacije"
NS = "org.otvorenizapis"
CRYPTO_NOTE = "provjerena je struktura; kriptografski potpis nije provjeren"

HEAD_RE = re.compile(r"^## Recenzija (\d+)\s+—\s+(.+?)\s*$")
FIRST_RE = re.compile(r"^(?P<name>.+?)\s+\(operator:\s*(?P<operator>[^,]+),\s*model\s+(?P<model>[^,]+),\s*(?P<date>[^)]+)\)$")
FIELD_RE = re.compile(r"^-\s+\*\*(?P<key>[^*:]+?):?\*\*:?\s*(?P<val>.+?)\s*$")
HR_MONTHS = ["siječnja", "veljače", "ožujka", "travnja", "svibnja", "lipnja", "srpnja", "kolovoza",
             "rujna", "listopada", "studenoga", "prosinca"]


@dataclass
class Review:
    number: int
    name: str
    line_no: int
    fields: Dict[str, str] = field(default_factory=dict)
    style: str = ""          # zaglavlje | popis
    body: str = ""

    @property
    def kind(self) -> str:
        if self.fields.get("ORCID"):
            return "ljudska"
        if self.fields.get("Model") and self.fields.get("Operator") and self.fields.get("Datum"):
            return "strojna"
        return "nepoznato"


def parse_date(text: str) -> Optional[str]:
    text = text.strip().rstrip(".")
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", text)
    if m:
        return text
    m = re.match(r"^(\d{1,2})\.\s*(\S+)\s+(\d{4})$", text)
    if m and m.group(2) in HR_MONTHS:
        return f"{m.group(3)}-{HR_MONTHS.index(m.group(2)) + 1:02d}-{int(m.group(1)):02d}"
    return None


def parse_reviews(text: str) -> List[Review]:
    reviews: List[Review] = []
    cur = None
    body: List[str] = []
    for no, line in enumerate(text.splitlines(), start=1):
        m = HEAD_RE.match(line)
        if m:
            if cur:
                cur.body = "\n".join(body).strip()
            cur = Review(int(m.group(1)), m.group(2), no)
            body = []
            fm = FIRST_RE.match(m.group(2))
            if fm:
                cur.name = fm.group("name")
                cur.fields = {"Operator": fm.group("operator").strip(), "Model": fm.group("model").strip(),
                              "Datum": fm.group("date").strip()}
                cur.style = "zaglavlje"
            reviews.append(cur)
            continue
        if cur is None:
            continue
        fm = FIELD_RE.match(line)
        if fm and not body_has_text(body):
            key = fm.group("key").strip()
            val = fm.group("val").strip().strip("`")
            cur.fields[key] = val
            cur.style = cur.style or "popis"
            continue
        body.append(line)
    if cur:
        cur.body = "\n".join(body).strip()
    return reviews


def body_has_text(body: List[str]) -> bool:
    return any(l.strip() for l in body)


def check_reviews(ctx: Context) -> List[Result]:
    G = "struktura"
    out: List[Result] = []
    p = ctx.path(RECENZIJE)
    if not os.path.isfile(p):
        return [Result(RECENZIJE, "datoteka postoji", PAD, "postoji", "ne postoji", group=G)]
    text = read_text(p)
    record = records.review_record_file(text)
    record_hash = ctx.actual_sha.get(record) if record else None
    reviews = parse_reviews(text)
    if not reviews:
        return [Result(RECENZIJE, "recenzije", PAD, "barem jedna recenzija", "nijedna", group=G)]
    for i, r in enumerate(reviews, start=1):
        subj = f"Recenzija {r.number} ({r.name})"
        if r.number != i:
            out.append(Result(subj, "redni broj", PAD, str(i), str(r.number), group=G))
        expected_style = "zaglavlje" if i == 1 else "popis"
        out.append(Result(subj, "oblik metapodataka", PROLAZ if r.style == expected_style else PAD,
                          "operater, model i datum u zaglavlju" if i == 1 else "popis polja",
                          {"zaglavlje": "u zaglavlju", "popis": "popis polja"}.get(r.style, "nije pronađen"),
                          line_info(r), group=G))
        for key in ("Operator", "Model", "Datum"):
            if not r.fields.get(key):
                out.append(Result(subj, f"polje {key}", PAD, "navedeno", "nedostaje", group=G))
        d = r.fields.get("Datum")
        if d and parse_date(d) is None:
            out.append(Result(subj, "format datuma", PAD, "GGGG-MM-DD ili „27. prosinca 2026.”", d, group=G))
        if i > 1:
            h = r.fields.get("Hash zapisa (SHA-256)")
            if not h:
                out.append(Result(subj, "polje Hash zapisa (SHA-256)", PAD, "navedeno", "nedostaje", group=G))
            elif record_hash:
                out.append(Result(subj, "Hash zapisa prema datoteci", PROLAZ if h == record_hash else PAD,
                                  record_hash, h, group=G))
        out.append(Result(subj, "vrsta recenzije", PROLAZ if r.kind != "nepoznato" else PAD,
                          "ljudska (ORCID) ili strojna (operater, model, datum)", r.kind, group=G))
        if r.kind == "strojna":
            out.append(Result(subj, "kriptografski potpis", NEPROVJERENO, "atestacija EAS ili NIP-32", "nije priložena",
                              note="recenzija je potpisana imenom u tekstu; kriptografska atestacija ne postoji",
                              required=False, group=G))
    return out


def line_info(r: Review) -> str:
    return f"redak {r.line_no}"


def load_schema(name: str) -> dict:
    with open(os.path.join(SCHEMA_DIR, name), "rb") as f:
        return json.loads(f.read().decode("utf-8"))


def archived_hashes(ctx: Context) -> Dict[str, str]:
    return {e.sha256: e.name for e in ctx.entries}


def check_attestations(ctx: Context) -> List[Result]:
    G = "atestacije"
    d = ctx.path(ATTESTATION_DIR)
    files = []
    if os.path.isdir(d):
        for base, _, names in os.walk(d):
            for n in sorted(names):
                if n.endswith(".json"):
                    files.append(os.path.join(base, n))
    if not files:
        return [Result(ATTESTATION_DIR, "atestacije", PROLAZ, "nula ili više datoteka .json", "nema atestacija",
                       note="nema se što provjeriti", group=G)]
    schemas = {"eas": load_schema("eas-attestation.schema.json"),
               "nostr-nip32": load_schema("nostr-nip32-label.schema.json")}
    hashes = archived_hashes(ctx)
    out = []
    for fp in sorted(files):
        rel = os.path.relpath(fp, ctx.root).replace(os.sep, "/")
        try:
            with open(fp, "rb") as f:
                doc = json.loads(f.read().decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as e:
            out.append(Result(rel, "JSON", PAD, "ispravan JSON (UTF-8)", str(e)[:120], group=G))
            continue
        fmt = doc.get("format") if isinstance(doc, dict) else None
        if fmt not in schemas:
            out.append(Result(rel, "format", PAD, "eas ili nostr-nip32", repr(fmt), group=G))
            continue
        errs = validate(doc, schemas[fmt])
        if fmt == "nostr-nip32" and not errs:
            errs.extend(nip32_semantics(doc))
        out.append(Result(rel, f"struktura prema shemi {fmt}", PAD if errs else PROLAZ, "bez pogrešaka",
                          "; ".join(errs[:5]) if errs else "bez pogrešaka", note=CRYPTO_NOTE, group=G))
        h = doc.get("zapis_sha256")
        if h:
            out.append(Result(rel, "hash zapisa u arhivi", PROLAZ if h in hashes else PAD, "hash iz ARWEAVE.md",
                              f"{h} ({hashes.get(h, 'nije u arhivi')})", group=G))
        out.append(Result(rel, "kriptografski potpis", NEPROVJERENO, "provjera potpisa", "nije izvršena",
                          note="ova verzija alata ne provjerava potpise", required=False, group=G))
    return out


def nip32_semantics(doc) -> List[str]:
    errs = []
    tags = doc["event"]["tags"]
    if ["L", NS] not in tags:
        errs.append(f"$.event.tags: nedostaje [\"L\", \"{NS}\"]")
    labels = [t for t in tags if t[0] == "l"]
    if not any(len(t) >= 3 and t[2] == NS and t[1] == doc["vrsta"] for t in labels):
        errs.append(f"$.event.tags: nedostaje [\"l\", \"{doc['vrsta']}\", \"{NS}\"]")
    x = [t[1] for t in tags if t[0] == "x"]
    if doc["zapis_sha256"] not in x:
        errs.append("$.event.tags: nedostaje [\"x\", zapis_sha256]")
    return errs
