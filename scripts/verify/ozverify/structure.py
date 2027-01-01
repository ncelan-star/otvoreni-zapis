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
from .catalog import CATALOG
from .jsonschema_lite import validate
from .local import Context, RECENZIJE
from .model import Result, PROLAZ, PAD, UPOZORENJE, NEPROVJERENO
from .util import read_text, sha256_file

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


def review_files(ctx: Context) -> List[str]:
    """RECENZIJE.md, zatim RECENZIJE-*.md redom iz kataloga i oni kojih u katalogu nema."""
    found = {n for n in os.listdir(ctx.root) if re.match(r"^RECENZIJE-.+\.md$", n)}
    ordered = [RECENZIJE]
    for z in ctx.catalog or []:
        for n in z["recenzije"]:
            if n not in ordered:
                ordered.append(n)
    return ordered + sorted(found - set(ordered))


def check_reviews(ctx: Context) -> List[Result]:
    out: List[Result] = []
    counts: Dict[str, int] = {}   # broj recenzija po zapisu; numeracija se nastavlja kroz datoteke
    for name in review_files(ctx):
        out.extend(_check_review_file(ctx, name, counts))
    return out


def _check_review_file(ctx: Context, name: str, counts: Dict[str, int]) -> List[Result]:
    G = "struktura"
    out: List[Result] = []
    first_file = name == RECENZIJE
    p = ctx.path(name)
    if not os.path.isfile(p):
        return [Result(name, "datoteka postoji", PAD, "postoji", "ne postoji", group=G)]
    text = read_text(p)
    item = next((z for z in ctx.catalog or [] if name in z["recenzije"]), None)
    if ctx.catalog is not None and item is None:
        out.append(Result(name, "navedena u katalogu stranice", PAD, CATALOG, "nije navedena",
                          note="recenzije iz ove datoteke ne bi bile prikazane", group=G))
    record = records.review_record_file(text)
    record_hash = None
    if record and os.path.isfile(ctx.path(record)):
        record_hash = ctx.actual_sha.get(record) or sha256_file(ctx.path(record))
    if not first_file:
        claim = next((c.value for c in records.review_hash_claims(text)), None)
        out.append(Result(name, "zapis u zaglavlju", PROLAZ if record_hash and claim == record_hash else PAD,
                          record_hash or "SHA-256 (<postojeća datoteka>): <hash>", claim or "nije naveden", group=G))
        if item and record and record != item["markdown"]:
            out.append(Result(name, "zapis prema katalogu", PAD, item["markdown"], record, group=G))
    for no, line in enumerate(text.splitlines(), start=1):
        if re.match(r"^#+\s*Recenzija\b", line) and not HEAD_RE.match(line):
            out.append(Result(name, f"naslov recenzije, redak {no}", PAD, "## Recenzija N — naziv", line, group=G))
    reviews = parse_reviews(text)
    if not reviews:
        out.append(Result(name, "recenzije", PAD if first_file else PROLAZ,
                          "barem jedna recenzija" if first_file else "nula ili više recenzija", "nijedna", group=G))
        return out
    start = counts.get(record or name, 0)
    counts[record or name] = start + len(reviews)
    for i, r in enumerate(reviews, start=1):
        subj = f"Recenzija {r.number} ({r.name})" if first_file else f"{name}: recenzija {r.number} ({r.name})"
        header = first_file and i == 1
        if r.number != start + i:
            out.append(Result(subj, "redni broj", PAD, str(start + i), str(r.number), group=G))
        out.append(Result(subj, "oblik metapodataka", PROLAZ if r.style == ("zaglavlje" if header else "popis") else PAD,
                          "operater, model i datum u zaglavlju" if header else "popis polja",
                          {"zaglavlje": "u zaglavlju", "popis": "popis polja"}.get(r.style, "nije pronađen"),
                          line_info(r), group=G))
        orcid = r.fields.get("ORCID")
        for key in (("Datum",) if orcid else ("Operator", "Model", "Datum")):
            if not r.fields.get(key):
                out.append(Result(subj, f"polje {key}", PAD, "navedeno", "nedostaje", group=G))
        if orcid and not re.match(r"^\d{4}-\d{4}-\d{4}-\d{3}[\dX]$", orcid):
            out.append(Result(subj, "format ORCID-a", PAD, "0000-0000-0000-0000", orcid, group=G))
        d = r.fields.get("Datum")
        if d and parse_date(d) is None:
            out.append(Result(subj, "format datuma", PAD, "GGGG-MM-DD ili „27. prosinca 2026.”", d, group=G))
        if not header:
            h = r.fields.get("Hash zapisa (SHA-256)")
            if not h:
                out.append(Result(subj, "polje Hash zapisa (SHA-256)", PAD, "navedeno", "nedostaje", group=G))
            elif record_hash:
                out.append(Result(subj, "Hash zapisa prema datoteci", PROLAZ if h == record_hash else PAD,
                                  record_hash, h, group=G))
        out.append(Result(subj, "vrsta recenzije", PROLAZ if r.kind != "nepoznato" else PAD,
                          "ljudska (ORCID) ili strojna (operater, model, datum)", r.kind, group=G))
        if r.kind != "nepoznato":
            out.append(Result(subj, "kriptografski potpis", NEPROVJERENO, "atestacija EAS ili NIP-32", "nije provjeren",
                              note="recenzija je potpisana imenom u tekstu; atestacije se provjeravaju zasebno",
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
