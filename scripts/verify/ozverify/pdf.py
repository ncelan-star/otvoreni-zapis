"""Brojanje stranica PDF-a standardnom bibliotekom.

Čita nekomprimiranu strukturu objekata: trailer /Root -> katalog /Pages ->
stablo /Kids. Broj iz /Count mora se slagati s brojem listova /Page u stablu.
Ako struktura nije čitljiva (npr. objekti u komprimiranim /ObjStm tokovima
ili nedostaje trailer), vraća None i razlog, pa se provjera prijavljuje kao
NEPROVJERENO.
"""
import re
from typing import Dict, Optional, Tuple

OBJ_RE = re.compile(rb"(?<![0-9])(\d+)\s+(\d+)\s+obj\b(.*?)\bendobj", re.DOTALL)
REF_RE = re.compile(rb"(\d+)\s+(\d+)\s+R\b")


def _objects(data: bytes) -> Dict[int, bytes]:
    objs: Dict[int, bytes] = {}
    for m in OBJ_RE.finditer(data):
        body = m.group(3)
        # Tijelo bez sadržaja toka (stream ... endstream)
        s = body.find(b"stream")
        if s != -1:
            body = body[:s]
        objs[int(m.group(1))] = body  # zadnja definicija pobjeđuje (inkrementalne izmjene)
    return objs


def _dict_ref(body: bytes, key: bytes) -> Optional[int]:
    m = re.search(rb"/" + key + rb"\s+(\d+)\s+\d+\s+R", body)
    return int(m.group(1)) if m else None


def _type(body: bytes) -> Optional[bytes]:
    m = re.search(rb"/Type\s*/(\w+)", body)
    return m.group(1) if m else None


def count_pages(data: bytes) -> Tuple[Optional[int], str]:
    if not data.startswith(b"%PDF-"):
        return None, "datoteka ne počinje zaglavljem %PDF-"
    objs = _objects(data)
    if not objs:
        return None, "nisu pronađeni objekti"
    trailers = re.findall(rb"trailer\s*<<(.*?)>>", data, re.DOTALL)
    root = None
    for t in reversed(trailers):
        root = _dict_ref(t, b"Root")
        if root is not None:
            break
    if root is None:
        # Cross-reference stream: /Root u objektu tipa XRef
        for body in objs.values():
            if _type(body) == b"XRef":
                root = _dict_ref(body, b"Root")
        if root is None:
            return None, "trailer /Root nije pronađen"
    if root not in objs:
        return None, "katalog nije dostupan (moguće komprimirani objekti /ObjStm)"
    pages_ref = _dict_ref(objs[root], b"Pages")
    if pages_ref is None or pages_ref not in objs:
        return None, "objekt /Pages nije dostupan"
    cm = re.search(rb"/Count\s+(\d+)", objs[pages_ref])
    if not cm:
        return None, "/Count nije pronađen"
    declared = int(cm.group(1))

    leaves = 0
    seen = set()
    stack = [pages_ref]
    while stack:
        n = stack.pop()
        if n in seen:
            return None, "petlja u stablu stranica"
        seen.add(n)
        body = objs.get(n)
        if body is None:
            return None, f"objekt {n} iz stabla stranica nije dostupan"
        t = _type(body)
        if t == b"Pages":
            km = re.search(rb"/Kids\s*\[(.*?)\]", body, re.DOTALL)
            if not km:
                return None, f"objekt {n} nema /Kids"
            stack.extend(int(r.group(1)) for r in REF_RE.finditer(km.group(1)))
        elif t == b"Page":
            leaves += 1
        else:
            return None, f"neočekivan tip objekta {n} u stablu stranica"
    if leaves != declared:
        return None, f"/Count ({declared}) i broj listova ({leaves}) se razlikuju"
    return declared, "stablo /Pages pročitano"


def pdf_title(data: bytes) -> Optional[str]:
    """Naslov iz /Info /Title (hex UTF-16BE ili literalni niz)."""
    m = re.search(rb"/Title\s*<([0-9A-Fa-f\s]+)>", data)
    if m:
        raw = bytes.fromhex(m.group(1).decode().replace(" ", "").replace("\n", ""))
        if raw.startswith(b"\xfe\xff"):
            return raw[2:].decode("utf-16-be", "replace")
        return raw.decode("latin-1")
    m = re.search(rb"/Title\s*\((.*?)(?<!\\)\)", data, re.DOTALL)
    if m:
        raw = m.group(1)
        if raw.startswith(b"\xfe\xff"):
            return raw[2:].decode("utf-16-be", "replace")
        return raw.decode("latin-1")
    return None
