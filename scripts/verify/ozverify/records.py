"""Čitanje podataka iz ARWEAVE.md, RECENZIJE.md, PRAVILNIK.md i drugih zapisa.

Funkcije rade nad tekstom, pa se mogu primijeniti i na stare Git verzije.
"""
import re
from dataclasses import dataclass
from typing import Dict, List, Optional

HEX64 = re.compile(r"\b[0-9a-f]{64}\b")
# Veličina u bajtovima: "149.894 B", "19709 B"
SIZE_RE = re.compile(r"(?<![\d.,])(\d{1,3}(?:\.\d{3})+|\d+)\s?B\b")
PAGES_RE = re.compile(r"(\d+)\s+stranic(?:a|e|u)?\b", re.IGNORECASE)
HASH_LABEL_RE = re.compile(r"SHA-256\s*\(\s*`?([\w.\-/]+)`?\s*\)\s*:\s*`?([0-9a-f]{64})`?")
REVIEW_HASH_RE = re.compile(r"Hash zapisa\s*\(SHA-256\)\s*:?\**\s*:?\s*`?([0-9a-f]{64})`?")


@dataclass
class Entry:
    name: str
    size: Optional[int]
    size_text: str
    sha256: str
    tx_id: str
    link: str
    pages: Optional[int] = None
    line_no: int = 0


def parse_size(text: str) -> Optional[int]:
    m = SIZE_RE.search(text)
    if not m:
        return None
    return int(m.group(1).replace(".", ""))


def format_size(n: Optional[int]) -> str:
    if n is None:
        return "—"
    s = f"{n:,}".replace(",", ".")
    return f"{s} B"


def _cells(line: str) -> List[str]:
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [c.strip() for c in line.split("|")]


def _strip_code(s: str) -> str:
    return s.strip().strip("`").strip()


def parse_table(text: str) -> List[Entry]:
    """Čita tablicu zapisa: stupci se prepoznaju po zaglavlju."""
    lines = text.splitlines()
    entries: List[Entry] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.strip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|[\s:\-|]+\|\s*$", lines[i + 1]):
            header = [h.lower() for h in _cells(line)]
            col = {}
            for idx, h in enumerate(header):
                if "dokument" in h or "datoteka" in h:
                    col.setdefault("name", idx)
                elif "veličina" in h or "velicina" in h:
                    col.setdefault("size", idx)
                elif "sha-256" in h or "sha256" in h:
                    col.setdefault("sha", idx)
                elif "transaction" in h or ("arweave" in h and "id" in h):
                    col.setdefault("id", idx)
                elif "poveznica" in h:
                    col.setdefault("link", idx)
                elif "stranic" in h:
                    col.setdefault("pages", idx)
            if "name" in col and "sha" in col:
                j = i + 2
                while j < len(lines) and lines[j].strip().startswith("|"):
                    cells = _cells(lines[j])

                    def get(key):
                        k = col.get(key)
                        return cells[k] if k is not None and k < len(cells) else ""

                    size_text = get("size")
                    pages_text = get("pages")
                    pm = re.search(r"\d+", pages_text or "")
                    entries.append(Entry(
                        name=_strip_code(get("name")),
                        size=parse_size(size_text),
                        size_text=size_text,
                        sha256=_strip_code(get("sha")).lower(),
                        tx_id=_strip_code(get("id")),
                        link=_strip_code(get("link")),
                        pages=int(pm.group(0)) if pm else None,
                        line_no=j + 1,
                    ))
                    j += 1
                i = j
                continue
        i += 1
    return entries


def parse_tags(text: str) -> Dict[str, str]:
    """Čita odjeljak oznaka: '- `Ime`: `vrijednost`' ili '- Ime: vrijednost'."""
    tags: Dict[str, str] = {}
    in_tags = False
    for line in text.splitlines():
        if line.startswith("#"):
            in_tags = "oznake" in line.lower() or "tags" in line.lower()
            continue
        if not in_tags:
            continue
        m = re.match(r"^\s*-\s*`?([A-Za-z0-9\-]+)`?\s*:\s*(.*)$", line)
        if m:
            tags[m.group(1)] = m.group(2).strip()
    return tags


def tag_value(raw: str) -> str:
    """Prva vrijednost u backtickovima ili cijeli tekst."""
    m = re.search(r"`([^`]*)`", raw)
    return m.group(1) if m else raw.strip()


def essay_title_from_tags(raw: str) -> Optional[str]:
    m = re.search(r"za esej:\s*`([^`]+)`", raw)
    if m:
        return m.group(1)
    if "`" not in raw and raw and "naziv" not in raw.lower():
        return raw.strip()
    return None


def signer(text: str) -> Dict[str, str]:
    out = {}
    m = re.search(r"0x[0-9a-fA-F]{40}", text)
    if m:
        out["evm"] = m.group(0)
    m = re.search(r"Arweave owner\s*`([A-Za-z0-9_\-]{43})`", text)
    if m:
        out["owner"] = m.group(1)
    return out


@dataclass
class Claim:
    """Tvrdnja o datoteci pronađena u tekstu (veličina, broj stranica, hash, ID)."""
    file: str
    kind: str        # size | pages | sha256 | tx_id
    value: str
    line_no: int
    line: str


def extract_claims(text: str, known_files: List[str]) -> List[Claim]:
    """Izvlači tvrdnje iz tablice i proze. Redak se veže za datoteku koju spominje.

    Redak koji spominje 'PDF' bez imena datoteke veže se za jedinu poznatu .pdf datoteku.
    """
    claims: List[Claim] = []
    table = parse_table(text)
    table_lines = {e.line_no for e in table}
    for e in table:
        if e.size is not None:
            claims.append(Claim(e.name, "size", str(e.size), e.line_no, e.size_text))
        if e.pages is not None:
            claims.append(Claim(e.name, "pages", str(e.pages), e.line_no, ""))
        if e.sha256:
            claims.append(Claim(e.name, "sha256", e.sha256, e.line_no, ""))
        if e.tx_id:
            claims.append(Claim(e.name, "tx_id", e.tx_id, e.line_no, ""))
    pdfs = [f for f in known_files if f.lower().endswith(".pdf")]
    for no, line in enumerate(text.splitlines(), start=1):
        if no in table_lines:
            continue
        mentioned = [f for f in known_files if f in line]
        if not mentioned and re.search(r"\bPDF\b", line) and len(pdfs) == 1:
            mentioned = [pdfs[0]]
        for m in HASH_LABEL_RE.finditer(line):
            claims.append(Claim(m.group(1), "sha256", m.group(2), no, line.strip()))
        if len(mentioned) != 1:
            continue
        f = mentioned[0]
        for m in SIZE_RE.finditer(line):
            claims.append(Claim(f, "size", m.group(1).replace(".", ""), no, line.strip()))
        for m in PAGES_RE.finditer(line):
            claims.append(Claim(f, "pages", m.group(1), no, line.strip()))
    return claims


def review_record_file(text: str) -> Optional[str]:
    m = HASH_LABEL_RE.search(text)
    return m.group(1) if m else None


def review_hash_claims(text: str) -> List[Claim]:
    """Hashovi iz RECENZIJE.md: zaglavlje 'SHA-256 (datoteka)' i polja 'Hash zapisa'."""
    claims = []
    record = review_record_file(text)
    for no, line in enumerate(text.splitlines(), start=1):
        for m in HASH_LABEL_RE.finditer(line):
            claims.append(Claim(m.group(1), "sha256", m.group(2), no, line.strip()))
        for m in REVIEW_HASH_RE.finditer(line):
            if record:
                claims.append(Claim(record, "sha256", m.group(1), no, line.strip()))
    return claims


# --- Naslovi -------------------------------------------------------------

QUOTE_RE = re.compile(r"„([^”]+)”")


def md_h1(text: str) -> Optional[str]:
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return None


def quoted_record_title(text: str, marker: str) -> Optional[str]:
    """Naslov u navodnicima „…” u retku koji sadrži marker (npr. 'Zapis:')."""
    for line in text.splitlines():
        if marker in line:
            m = QUOTE_RE.search(line)
            if m:
                return m.group(1)
    return None
