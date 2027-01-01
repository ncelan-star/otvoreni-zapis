"""Lokalna (offline) provjera datoteka prema ARWEAVE.md, RECENZIJE.md i PRAVILNIK.md."""
import os
from typing import List, Optional

from . import records
from .catalog import CATALOG, load_catalog
from .model import Result, PROLAZ, PAD, UPOZORENJE, NEPROVJERENO
from .pdf import count_pages, pdf_title
from .records import format_size
from .util import sha256_file, read_text, read_bytes

ARWEAVE = "ARWEAVE.md"
RECENZIJE = "RECENZIJE.md"
PRAVILNIK = "PRAVILNIK.md"
SPEC = "specifikacija-v01.md"
README = "README.md"
DEFAULT_ESSAY = "slijepa-proba.md"


class Context:
    """Podaci pročitani iz korijena repozitorija, zajednički svim provjerama."""

    def __init__(self, root: str):
        self.root = root
        self.arweave_text: Optional[str] = None
        self.entries: List[records.Entry] = []
        self.tags = {}
        self.actual_sha = {}
        self.actual_size = {}
        self._pages = {}
        self.catalog = None
        self.catalog_error = None
        try:
            self.catalog = load_catalog(root)
        except ValueError as e:
            self.catalog_error = str(e)
        p = os.path.join(root, ARWEAVE)
        if os.path.isfile(p):
            self.arweave_text = read_text(p)
            self.entries = records.parse_table(self.arweave_text)
            self.tags = records.parse_tags(self.arweave_text)
        for e in self.entries:
            fp = self.path(e.name)
            if os.path.isfile(fp):
                self.actual_sha[e.name] = sha256_file(fp)
                self.actual_size[e.name] = os.path.getsize(fp)

    def path(self, name):
        return os.path.join(self.root, name)

    def entry(self, name):
        for e in self.entries:
            if e.name == name:
                return e
        return None

    @property
    def known_files(self):
        return [e.name for e in self.entries]

    @property
    def essay_md(self) -> str:
        tag = records.tag_value(self.tags.get("SHA-256", ""))
        for e in self.entries:
            if e.sha256 == tag and e.name.endswith(".md"):
                return e.name
        return DEFAULT_ESSAY

    @property
    def essay_pdf(self) -> str:
        return self.essay_md[:-3] + ".pdf"

    @property
    def essay_hash(self) -> str:
        return records.tag_value(self.tags.get("SHA-256", ""))

    def catalog_item(self, name):
        """Esej iz kataloga kojemu datoteka pripada (Markdown, PDF, recenzije ili popratni dokument)."""
        for z in self.catalog or []:
            if name in (z["markdown"], z["pdf"]) or name in z["recenzije"] or name in (z.get("popratni") or []):
                return z
        return None

    def pages(self, name):
        if name not in self._pages:
            fp = self.path(name)
            if not os.path.isfile(fp):
                self._pages[name] = (None, "datoteka ne postoji")
            else:
                self._pages[name] = count_pages(read_bytes(fp))
        return self._pages[name]


def check_claim(ctx: Context, claim: records.Claim, source: str, group="lokalno",
                mismatch_status=PAD, label_suffix="") -> Optional[Result]:
    name = claim.file
    where = f"{source}:{claim.line_no}{label_suffix}"
    fp = ctx.path(name)
    if claim.kind == "tx_id":
        cur = ctx.entry(name)
        if cur is None or cur.tx_id == claim.value:
            return Result(name, f"Arweave ID u {where}", PROLAZ, claim.value,
                          cur.tx_id if cur else "—", group=group)
        return Result(name, f"Arweave ID u {where}", mismatch_status, claim.value, cur.tx_id, group=group)
    if not os.path.isfile(fp):
        return Result(name, f"datoteka iz {where}", PAD, "postoji", "ne postoji", group=group)
    if claim.kind == "sha256":
        actual = ctx.actual_sha.get(name) or sha256_file(fp)
        st = PROLAZ if actual == claim.value else mismatch_status
        return Result(name, f"SHA-256 prema {where}", st, claim.value, actual, group=group)
    if claim.kind == "size":
        actual = os.path.getsize(fp)
        st = PROLAZ if actual == int(claim.value) else mismatch_status
        return Result(name, f"veličina prema {where}", st, format_size(int(claim.value)),
                      format_size(actual), group=group)
    if claim.kind == "pages":
        n, why = ctx.pages(name)
        if n is None:
            return Result(name, f"broj stranica prema {where}", NEPROVJERENO, claim.value, None,
                          note=f"provjera nije izvršena: {why}", group=group)
        st = PROLAZ if n == int(claim.value) else mismatch_status
        return Result(name, f"broj stranica prema {where}", st, claim.value, str(n), group=group)
    return None


def check_local(ctx: Context) -> List[Result]:
    out: List[Result] = []
    if ctx.arweave_text is None:
        out.append(Result(ARWEAVE, "datoteka postoji", PAD, "postoji", "ne postoji"))
        return out
    if not ctx.entries:
        out.append(Result(ARWEAVE, "tablica zapisa", PAD, "tablica s nazivom, veličinom, SHA-256 i ID-em",
                          "tablica nije pronađena"))
        return out

    if ctx.catalog_error:
        out.append(Result(CATALOG, "katalog", PAD, "ispravan JSON s obaveznim poljima", ctx.catalog_error))

    # Obavezni zapisi: Markdown i PDF eseja
    for req in (ctx.essay_md, ctx.essay_pdf):
        if ctx.entry(req) is None:
            out.append(Result(req, "redak u tablici ARWEAVE.md", PAD, "naveden", "nije naveden"))

    for e in ctx.entries:
        fp = ctx.path(e.name)
        if not os.path.isfile(fp):
            out.append(Result(e.name, "datoteka postoji", PAD, "postoji", "ne postoji"))
            continue
        actual = ctx.actual_sha[e.name]
        out.append(Result(e.name, "SHA-256 prema tablici ARWEAVE.md", PROLAZ if actual == e.sha256 else PAD,
                          e.sha256, actual))
        if e.size is None:
            out.append(Result(e.name, "veličina prema tablici ARWEAVE.md", PAD, "navedena veličina u B",
                              e.size_text or "nije navedena"))
        else:
            size = ctx.actual_size[e.name]
            out.append(Result(e.name, "veličina prema tablici ARWEAVE.md", PROLAZ if size == e.size else PAD,
                              format_size(e.size), format_size(size)))
        if not e.tx_id or len(e.tx_id) != 43:
            out.append(Result(e.name, "Arweave ID u tablici", PAD, "43 znaka (base64url)", e.tx_id or "nije naveden"))
        if e.name.lower().endswith(".pdf"):
            n, why = ctx.pages(e.name)
            if e.pages is None and n is not None:
                out.append(Result(e.name, "broj stranica (očitan)", PROLAZ, "nije naveden u ARWEAVE.md", str(n),
                                  note="ARWEAVE.md ne navodi broj stranica; očitana vrijednost je informativna"))
            elif e.pages is None:
                out.append(Result(e.name, "broj stranica (očitan)", NEPROVJERENO, "nije naveden", None,
                                  note=f"provjera nije izvršena: {why}", required=False))

    # Tvrdnje u prozi trenutačnog ARWEAVE.md (veličine, stranice); tablica je već provjerena
    table_lines = {e.line_no for e in ctx.entries}
    for c in records.extract_claims(ctx.arweave_text, ctx.known_files):
        if c.line_no in table_lines and c.kind in ("sha256", "size", "tx_id"):
            continue
        r = check_claim(ctx, c, ARWEAVE)
        if r:
            out.append(r)

    # Oznaka SHA-256 odnosi se na Markdown eseja
    if ctx.essay_hash:
        actual = ctx.actual_sha.get(ctx.essay_md)
        out.append(Result(ctx.essay_md, "oznaka SHA-256 u ARWEAVE.md", PROLAZ if actual == ctx.essay_hash else PAD,
                          ctx.essay_hash, actual or "—"))
    else:
        out.append(Result(ARWEAVE, "oznaka SHA-256", PAD, "navedena", "nije navedena"))

    # RECENZIJE.md i PRAVILNIK.md
    for doc in (RECENZIJE, PRAVILNIK):
        p = ctx.path(doc)
        if not os.path.isfile(p):
            out.append(Result(doc, "datoteka postoji", PAD, "postoji", "ne postoji"))
            continue
        text = read_text(p)
        claims = records.review_hash_claims(text) if doc == RECENZIJE else records.extract_claims(text, ctx.known_files)
        seen_files = set()
        for c in claims:
            if c.kind != "sha256":
                continue
            seen_files.add(c.file)
            r = check_claim(ctx, c, doc)
            if r:
                out.append(r)
        if doc == RECENZIJE:
            for f in (ctx.essay_md, ctx.essay_pdf):
                if f not in seen_files:
                    out.append(Result(f, f"SHA-256 u {doc}", NEPROVJERENO,
                                      ctx.entry(f).sha256 if ctx.entry(f) else None, "nije naveden",
                                      note=f"{doc} ne navodi hash ove datoteke", required=False))

    out.extend(check_titles(ctx))
    out.extend(check_spec_export(ctx))
    return out


def collect_titles(ctx: Context):
    titles = []
    if ctx.arweave_text:
        t = records.essay_title_from_tags(ctx.tags.get("Title", ""))
        if t:
            titles.append(("ARWEAVE.md (oznaka Title)", t))
    for doc, marker in ((RECENZIJE, "Zapis:"), (PRAVILNIK, "„"), (README, "prvi zapis")):
        p = ctx.path(doc)
        if os.path.isfile(p):
            t = records.quoted_record_title(read_text(p), marker)
            if t:
                titles.append((doc, t))
    p = ctx.path(ctx.essay_md)
    if os.path.isfile(p):
        t = records.md_h1(read_text(p))
        if t:
            titles.append((f"{ctx.essay_md} (naslov H1)", t))
    p = ctx.path(ctx.essay_pdf)
    if os.path.isfile(p):
        t = pdf_title(read_bytes(p))
        if t:
            titles.append((f"{ctx.essay_pdf} (metapodatak /Title)", t))
    return titles


def check_titles(ctx: Context) -> List[Result]:
    titles = collect_titles(ctx)
    if not titles:
        return [Result("naslov eseja", "usporedba naslova", NEPROVJERENO, None, None,
                       note="naslov nije pronađen", required=False)]
    ref_src, ref = titles[0]
    out = []
    for src, t in titles[1:]:
        st = PROLAZ if t == ref else UPOZORENJE
        out.append(Result("naslov eseja", f"{src} prema {ref_src}", st, ref, t, group="naslovi"))
    return out


def check_spec_export(ctx: Context) -> List[Result]:
    p = ctx.path(SPEC)
    if not os.path.isfile(p):
        return []
    text = read_text(p)
    out = []
    n = text.count("\\n")
    if n:
        out.append(Result(SPEC, "ostaci izvoza: doslovni znakovi \\n", UPOZORENJE, "0", str(n),
                          note="datoteka se ne ispravlja; ispravak ide kao nova verzija", group="izvoz"))
    markers = [m for m in ("</content>", "</page>", '"page_last_edited_at"', '"verification"') if m in text]
    if markers:
        out.append(Result(SPEC, "ostaci izvoza: završni Notionov zapis", UPOZORENJE, "nema", ", ".join(markers),
                          note="datoteka se ne ispravlja; ispravak ide kao nova verzija", group="izvoz"))
    if not out:
        out.append(Result(SPEC, "ostaci izvoza", PROLAZ, "nema", "nema", group="izvoz"))
    return out
