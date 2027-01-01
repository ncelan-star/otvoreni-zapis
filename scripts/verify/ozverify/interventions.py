"""Provjera INTERVENCIJE.md prema shemi intervencija."""
import json
import os
import re
from typing import List

from .jsonschema_lite import validate
from .local import Context
from .model import Result, PROLAZ, PAD
from .structure import load_schema
from .util import read_text

FILE = "INTERVENCIJE.md"
G = "intervencije"
BLOCK_RE = re.compile(r"```json\n(.*?)```", re.DOTALL)


def entry_blocks(text: str) -> List[str]:
    """Doslovni JSON blokovi iz odjeljka „Evidencija”."""
    m = re.search(r"^## Evidencija\s*$", text, re.MULTILINE)
    return BLOCK_RE.findall(text[m.end():]) if m else []


def check_interventions(ctx: Context) -> List[Result]:
    p = ctx.path(FILE)
    if not os.path.isfile(p):
        return [Result(FILE, "datoteka postoji", PAD, "postoji", "ne postoji", group=G)]
    text = read_text(p)
    if not re.search(r"^## Evidencija\s*$", text, re.MULTILINE):
        return [Result(FILE, "odjeljak „Evidencija”", PAD, "postoji", "ne postoji", group=G)]
    blocks = entry_blocks(text)
    if not blocks:
        return [Result(FILE, "unosi", PROLAZ, "nula ili više unosa", "nema unosa", group=G)]
    schema = load_schema("intervencija.schema.json")
    known = {e.sha256 for e in ctx.entries}
    out = []
    prev_id = 0
    removed = set()
    for i, raw in enumerate(blocks, start=1):
        subj = f"{FILE} unos {i}"
        try:
            doc = json.loads(raw)
        except ValueError as e:
            out.append(Result(subj, "JSON", PAD, "ispravan JSON", str(e)[:120], group=G))
            continue
        errs = validate(doc, schema)
        if isinstance(doc, dict):
            if doc.get("vrsta") == "zakonsko_uklanjanje_iz_prikaza":
                if doc.get("propis") not in ("DSA", "DMCA", "GDPR"):
                    errs.append("$.propis: obavezan za zakonsko uklanjanje (DSA, DMCA ili GDPR)")
                if doc.get("opseg") != "lokalni_prikaz":
                    errs.append("$.opseg: obavezno 'lokalni_prikaz'")
            h = doc.get("zapis_sha256")
            if doc.get("vrsta") == "zakonsko_uklanjanje_iz_prikaza" and isinstance(h, str):
                removed.add(h)
            elif doc.get("vrsta") == "vracanje_u_prikaz" and isinstance(h, str):
                if h not in removed:
                    errs.append("$.zapis_sha256: zapis nije uklonjen iz prikaza pa se ne može vratiti")
                removed.discard(h)
            if isinstance(doc.get("id"), int):
                if doc["id"] != prev_id + 1:
                    errs.append(f"$.id: očekivan {prev_id + 1}")
                prev_id = doc["id"]
        out.append(Result(subj, "struktura prema shemi intervencija", PAD if errs else PROLAZ, "bez pogrešaka",
                          "; ".join(errs[:5]) if errs else "bez pogrešaka", group=G))
        h = doc.get("zapis_sha256") if isinstance(doc, dict) else None
        if h and not errs:
            out.append(Result(subj, "hash zapisa u arhivi", PROLAZ if h in known else PAD, "hash iz ARWEAVE.md", h,
                              group=G))
    return out
