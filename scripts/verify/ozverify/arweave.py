"""Javna provjera Arweave zapisa, samo za čitanje i bez ključeva.

Razdvaja dvije tvrdnje:
  1. potvrda u bloku: block.height iz javnog GraphQL-a (ili /tx/<ID>/status kad vrati 200),
  2. objavljena dostupnost sadržaja: bajtovi s https://arweave.net/<ID> i njihov SHA-256.
Mrežna pogreška daje NEPROVJERENO (obavezna provjera), pa ukupni rezultat ne može biti prolaz.
"""
import json
import os
import time
import urllib.error
import urllib.request
from typing import Callable, Dict, List, Optional, Tuple

from . import records
from .catalog import CATALOG
from .local import Context
from .model import Result, PROLAZ, PAD, UPOZORENJE, NEPROVJERENO
from .util import read_text, sha256_bytes

GATEWAY = "https://arweave.net"
TIMEOUT = 20
RETRIES = 3
MAX_BYTES = 50 * 1024 * 1024
UA = "otvoreni-zapis-verify/0.1 (read-only)"


class NetError(Exception):
    pass


# Fetcher: (method, url, body|None, headers) -> (status, bytes)
Fetcher = Callable[[str, str, Optional[bytes], Dict[str, str]], Tuple[int, bytes]]


def urllib_fetcher(timeout=TIMEOUT) -> Fetcher:
    def fetch(method, url, body, headers):
        req = urllib.request.Request(url, data=body, method=method, headers={"User-Agent": UA, **headers})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:  # prati preusmjeravanja
                data = resp.read(MAX_BYTES + 1)
                if len(data) > MAX_BYTES:
                    raise NetError("odgovor je veći od dopuštene granice")
                return resp.status, data
        except urllib.error.HTTPError as e:
            return e.code, e.read(65536) if e.fp else b""
        except (urllib.error.URLError, OSError, ValueError) as e:
            raise NetError(str(getattr(e, "reason", e)))
    return fetch


class Client:
    def __init__(self, fetch: Fetcher, gateway=GATEWAY, retries=RETRIES, backoff=1.0, sleep=time.sleep):
        self.fetch = fetch
        self.gateway = gateway.rstrip("/")
        self.retries = retries
        self.backoff = backoff
        self.sleep = sleep

    def _call(self, method, url, body=None, headers=None, retry_statuses=(429, 500, 502, 503, 504)):
        last = None
        for attempt in range(self.retries):
            try:
                status, data = self.fetch(method, url, body, headers or {})
                if status in retry_statuses and attempt + 1 < self.retries:
                    last = NetError(f"HTTP {status}")
                else:
                    return status, data
            except NetError as e:
                last = e
            if attempt + 1 < self.retries:
                self.sleep(self.backoff * (2 ** attempt))
        raise NetError(f"{url}: {last} (pokušaja: {self.retries})")

    def graphql(self, ids: List[str]) -> Dict[str, dict]:
        q = ("query($ids:[ID!]){transactions(ids:$ids, first:100){edges{node{"
             "id owner{address} block{height timestamp} data{size} tags{name value}}}}}")
        body = json.dumps({"query": q, "variables": {"ids": ids}}).encode()
        status, data = self._call("POST", f"{self.gateway}/graphql", body, {"Content-Type": "application/json"})
        if status != 200:
            raise NetError(f"GraphQL HTTP {status}")
        try:
            payload = json.loads(data.decode("utf-8"))
            edges = payload["data"]["transactions"]["edges"]
        except (ValueError, KeyError, TypeError):
            raise NetError("GraphQL odgovor nije čitljiv")
        return {e["node"]["id"]: e["node"] for e in edges if e.get("node")}

    def tx_status(self, tx_id: str) -> Tuple[int, Optional[dict]]:
        status, data = self._call("GET", f"{self.gateway}/tx/{tx_id}/status", retry_statuses=(429, 500, 502, 503, 504))
        if status == 200:
            try:
                return status, json.loads(data.decode("utf-8"))
            except ValueError:
                return status, None
        return status, None

    def content(self, tx_id: str) -> Tuple[int, bytes]:
        return self._call("GET", f"{self.gateway}/{tx_id}")


def _tags(node) -> Dict[str, str]:
    return {t["name"]: t["value"] for t in (node.get("tags") or [])}


def expected_essay_tags(ctx: Context, name: str):
    """(Markdown eseja, datoteke eseja, očekivane oznake) za esej kojemu datoteka pripada.

    Prvi esej ima oznake zapisane u ARWEAVE.md; ostali ih dobivaju iz kataloga i
    vlastitog retka u tablici. Vraća None ako pripadnost eseju nije poznata.
    """
    common = {k: records.tag_value(v) for k, v in ctx.tags.items()}
    item = ctx.catalog_item(name)
    if item is None and ctx.catalog is not None and name not in (ctx.essay_md, ctx.essay_pdf):
        return None
    if item is None or item["markdown"] == ctx.essay_md:
        exp = {k: common[k] for k in ("SHA-256", "App-Name", "Author", "ORCID", "Series", "Version", "Source")
               if common.get(k)}
        title = records.essay_title_from_tags(ctx.tags.get("Title", ""))
        if title:
            exp["Title"] = title
        return ctx.essay_md, {ctx.essay_md, ctx.essay_pdf}, exp
    md = ctx.entry(item["markdown"])
    exp = {"SHA-256": md.sha256 if md else "redak Markdowna u ARWEAVE.md",
           "Author": item["autor"], "ORCID": item["orcid"], "Series": item["serija_naziv"],
           "Version": item.get("verzija", "0.1"), "Source": item["izvornik"], "Title": item["naslov"]}
    if common.get("App-Name"):
        exp["App-Name"] = common["App-Name"]
    return item["markdown"], {item["markdown"], item["pdf"]}, exp


def check_arweave(ctx: Context, client: Client) -> List[Result]:
    out: List[Result] = []
    G = "arweave"
    ids = [e.tx_id for e in ctx.entries if e.tx_id]
    if not ids:
        return [Result(records.__name__, "Arweave ID-evi", PAD, "barem jedan", "nema", group=G)]

    nodes: Dict[str, dict] = {}
    gql_error = None
    try:
        nodes = client.graphql(ids)
    except NetError as e:
        gql_error = str(e)
        out.append(Result("GraphQL", "dohvat metapodataka", NEPROVJERENO, "odgovor 200", None,
                          note=f"mrežna pogreška: {e}", group=G))

    signer = records.signer(ctx.arweave_text or "")

    for e in ctx.entries:
        name = e.name
        node = nodes.get(e.tx_id)
        # 1. Potvrda u bloku
        height = None
        if node and node.get("block") and node["block"].get("height") is not None:
            height = node["block"]["height"]
            out.append(Result(name, "potvrda u bloku (GraphQL)", PROLAZ, "block.height", f"blok {height}",
                              note=f"ID {e.tx_id}", group=G))
        else:
            try:
                st, js = client.tx_status(e.tx_id)
                if st == 200 and js and js.get("block_height") is not None:
                    out.append(Result(name, "potvrda u bloku (/tx/status)", PROLAZ, "HTTP 200",
                                      f"blok {js.get('block_height')}, potvrda: {js.get('number_of_confirmations')}",
                                      group=G))
                elif gql_error:
                    out.append(Result(name, "potvrda u bloku", NEPROVJERENO, "block.height", f"/tx/status HTTP {st}",
                                      note="GraphQL nedostupan; potvrda nije utvrđena", group=G))
                else:
                    why = "transakcija nije pronađena u GraphQL-u" if node is None else "transakcija nema blok"
                    out.append(Result(name, "potvrda u bloku", PAD, "block.height ili /tx/status 200",
                                      f"{why}; /tx/status HTTP {st}", group=G))
            except NetError as err:
                out.append(Result(name, "potvrda u bloku", NEPROVJERENO, "block.height", None,
                                  note=f"mrežna pogreška: {err}", group=G))

        # 2. Dostupnost sadržaja
        try:
            st, data = client.content(e.tx_id)
            if st != 200:
                out.append(Result(name, "dostupnost sadržaja", PAD, "HTTP 200", f"HTTP {st}", group=G))
            else:
                h = sha256_bytes(data)
                out.append(Result(name, "SHA-256 preuzetog sadržaja prema ARWEAVE.md",
                                  PROLAZ if h == e.sha256 else PAD, e.sha256, h, group=G))
                local = ctx.actual_sha.get(name)
                out.append(Result(name, "SHA-256 preuzetog sadržaja prema lokalnoj datoteci",
                                  PROLAZ if local and h == local else PAD, local or "lokalna datoteka ne postoji", h,
                                  group=G))
        except NetError as err:
            out.append(Result(name, "dostupnost sadržaja", NEPROVJERENO, "HTTP 200", None,
                              note=f"mrežna pogreška: {err}", group=G))

        # 3. Oznake
        if node is None:
            if not gql_error:
                out.append(Result(name, "oznake transakcije", PAD, "transakcija u GraphQL-u", "nije pronađena", group=G))
            continue
        tags = _tags(node)

        def cmp(tag, expected, status_if_diff=PAD, label=None):
            actual = tags.get(tag)
            st = PROLAZ if actual == expected else status_if_diff
            out.append(Result(name, label or f"oznaka {tag}", st, expected, actual if actual is not None else "nema",
                              group=G))

        cmp("File-Name", name)
        cmp("File-SHA-256", e.sha256)
        ct = "application/pdf" if name.lower().endswith(".pdf") else "text/markdown; charset=utf-8"
        cmp("Content-Type", ct)
        exp = expected_essay_tags(ctx, name)
        if exp is None:
            out.append(Result(name, "pripadnost eseju", NEPROVJERENO, f"zapis naveden u {CATALOG}", "nije naveden",
                              note="bez kataloga nije poznato na koji se esej odnose oznake SHA-256 i Source", group=G))
        else:
            essay_md, essay_files, tags_expected = exp
            title_expected = tags_expected.pop("Title", None)
            for k, v in tags_expected.items():
                cmp(k, v, label="oznaka SHA-256 (hash Markdowna eseja)" if k == "SHA-256" else None)
            title = tags.get("Title")
            if name in essay_files and title_expected:
                cmp("Title", title_expected, label="oznaka Title prema zapisu")
                p = ctx.path(essay_md)
                h1 = records.md_h1(read_text(p)) if os.path.isfile(p) else None
                if h1 and title and title != h1:
                    out.append(Result(name, "oznaka Title prema naslovu H1 eseja", UPOZORENJE, h1, title, group=G))
            else:
                out.append(Result(name, "oznaka Title", PROLAZ if title else UPOZORENJE, "navedena", title or "nema",
                                  note="ARWEAVE.md ne propisuje točan naslov ovog dokumenta", group=G))
        owner = (node.get("owner") or {}).get("address", "")
        exp_owner = [v for v in (signer.get("evm"), signer.get("owner")) if v]
        if exp_owner:
            ok = owner.lower() in [v.lower() for v in exp_owner]
            out.append(Result(name, "potpisnik (owner)", PROLAZ if ok else PAD, " ili ".join(exp_owner), owner or "nema",
                              note="podudaranje adrese; kriptografski potpis nije provjeren", group=G))
    return out
