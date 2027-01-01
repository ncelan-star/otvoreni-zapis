"""Nepromjenjivost arhiviranih zapisa između osnovne i nove Git revizije.

- Arhivirani zapis = datoteka navedena u tablici ARWEAVE.md u osnovnoj reviziji.
  Izmjena, brisanje ili preimenovanje daje PAD.
- Registri (ARWEAVE.md, INTERVENCIJE.md) smiju se samo dopunjavati: svaki redak
  tablice iz osnovne revizije mora ostati doslovno sačuvan. JSON unosi u
  INTERVENCIJE.md moraju ostati doslovno isti i istim redom ispred novih.
- Nearhivirane datoteke recenzija (RECENZIJE-*.md) dopunjavaju se samo na kraju.
- Ispravci i prijevodi dodaju se kao nove datoteke s retkom
  „Prethodni SHA-256: <hash>” (u engleskom tekstu „Previous SHA-256: <hash>”); hash mora pripadati arhiviranom zapisu.
"""
import re
from typing import List, Set

from . import records
from .interventions import entry_blocks
from .gitutil import git, show, is_repo
from .model import Result, PROLAZ, PAD, UPOZORENJE, NEPROVJERENO

G = "nepromjenjivost"
REGISTERS = ("ARWEAVE.md", "INTERVENCIJE.md")
PREV_RE = re.compile(r"\b(?:Prethodni|Previous)\s+(?:SHA-256|hash)\s*:\s*`?([0-9a-f]{64})`?", re.IGNORECASE)
REVIEWS_RE = re.compile(r"^RECENZIJE-[^/]+\.md$")
ZERO = re.compile(r"^0+$")


def _table_rows(text: str) -> List[str]:
    return [l.rstrip() for l in text.splitlines() if l.strip().startswith("|") and not re.match(r"^\s*\|[\s:\-|]+\|\s*$", l)]


def _protected(path: str) -> bool:
    return path in REGISTERS or bool(REVIEWS_RE.match(path))


def _archived(root: str, rev: str):
    blob = show(root, rev, "ARWEAVE.md")
    if blob is None:
        return [], set()
    entries = records.parse_table(blob.decode("utf-8", "replace"))
    return entries, {e.sha256 for e in entries}


def check_immutability(root: str, base: str, head: str = "HEAD") -> List[Result]:
    if not is_repo(root):
        return [Result("Git", "nepromjenjivost", NEPROVJERENO, "Git repozitorij", "nije pronađen", group=G)]
    if not base or ZERO.match(base):
        return [Result("Git", "osnovna revizija", UPOZORENJE, "prethodni commit", base or "nije zadana",
                       note="prvi push grane; usporedba nije moguća", group=G)]
    if git(root, "rev-parse", "--verify", "--quiet", base + "^{commit}") is None:
        return [Result("Git", "osnovna revizija", NEPROVJERENO, base, "nije dostupna",
                       note="dohvati cijelu povijest (fetch-depth: 0)", group=G)]
    base_entries, base_hashes = _archived(root, base)
    head_entries, head_hashes = _archived(root, head)
    archived = {e.name for e in base_entries}
    out: List[Result] = []
    diff = git(root, "-c", "core.quotePath=false", "diff", "--name-status", "-M", base, head) or ""
    changed = set()
    added = []
    for line in diff.splitlines():
        parts = line.split("\t")
        code = parts[0]
        if code.startswith("R"):
            old, new = parts[1], parts[2]
            changed.add(old)
            if old in archived or _protected(old):
                out.append(Result(old, "preimenovanje", PAD, "nepromijenjeno", f"preimenovano u {new}", group=G))
            added.append(new)
        elif code.startswith("D"):
            changed.add(parts[1])
            if parts[1] in archived or _protected(parts[1]):
                out.append(Result(parts[1], "brisanje", PAD, "nepromijenjeno", "izbrisano", group=G))
        elif code.startswith("M") or code.startswith("T"):
            path = parts[1]
            changed.add(path)
            if path in archived:
                out.append(Result(path, "izmjena arhiviranog zapisa", PAD, "nepromijenjeno bajt po bajt", "izmijenjeno",
                                  note="ispravak ili prijevod dodaj kao novu datoteku s „Prethodni SHA-256” ili „Previous SHA-256”", group=G))
            elif path in REGISTERS:
                old = (show(root, base, path) or b"").decode("utf-8", "replace")
                new = (show(root, head, path) or b"").decode("utf-8", "replace")
                missing = [r for r in _table_rows(old) if r not in set(_table_rows(new))]
                out.append(Result(path, "registar se samo dopunjava", PAD if missing else PROLAZ,
                                  "svi raniji retci tablice sačuvani",
                                  f"nedostaje {len(missing)} redaka" if missing else "sačuvani", group=G))
                if path == "INTERVENCIJE.md":
                    before, after = entry_blocks(old), entry_blocks(new)
                    ok = after[:len(before)] == before
                    out.append(Result(path, "raniji unosi u evidenciji", PROLAZ if ok else PAD,
                                      f"prvih {len(before)} unosa doslovno sačuvano", "sačuvano" if ok else
                                      "raniji unos je izmijenjen, izbrisan ili premješten", group=G))
            elif REVIEWS_RE.match(path):
                old_b, new_b = show(root, base, path) or b"", show(root, head, path) or b""
                ok = new_b.startswith(old_b.rstrip())
                out.append(Result(path, "recenzije se samo dopunjavaju na kraju", PROLAZ if ok else PAD,
                                  "raniji sadržaj doslovno sačuvan", "sačuvan" if ok else "izmijenjen", group=G))
        elif code.startswith("A") or code.startswith("C"):
            added.append(parts[-1])
    for name in sorted(archived - changed):
        out.append(Result(name, "arhivirani zapis", PROLAZ, "nepromijenjeno", "nepromijenjeno", group=G))
    known = base_hashes | head_hashes
    for path in added:
        blob = show(root, head, path)
        if blob is None:
            continue
        try:
            text = blob.decode("utf-8")
        except UnicodeDecodeError:
            continue
        for m in PREV_RE.finditer(text):
            h = m.group(1)
            out.append(Result(path, "referenca na prethodni hash", PROLAZ if h in known else PAD,
                              "hash arhiviranog zapisa", h, group=G))
    if not out:
        out.append(Result("Git", "nepromjenjivost", PROLAZ, "nema arhiviranih zapisa", "—", group=G))
    return out
