"""Lokalna priprema novog zapisa (samo --dry-run).

Za Markdown esej računa SHA-256, priprema A4 PDF s ORCID-om i hashom u podnožju
(ako su dostupni pandoc i WeasyPrint) i sastavlja Arweave oznake prema ARWEAVE.md.
Izlaz sprema u novu mapu i odbija prepisati postojeće datoteke.
Upload je u ovoj verziji onemogućen.
"""
import argparse
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DEFAULTS = {
    "app": "OtvoreniZapis",
    "author": "Nikola Čelan",
    "orcid": "0009-0001-6517-5376",
    "series": "Filozofija umjetne inteligencije",
    "version": "0.1",
}
# Natpisi u PDF-u i naziv serije prema jeziku zapisa (--lang).
LANGS = {
    "hr": {
        "series": DEFAULTS["series"],
        "version": "verzija",
        "md_hash": "SHA-256 izvornog Markdowna",
    },
    "en": {
        "series": "Philosophy of Artificial Intelligence",
        "version": "version",
        "md_hash": "SHA-256 of the source Markdown",
    },
}
DEFAULT_LANG = "hr"
EXIT_OK, EXIT_ERR, EXIT_UPLOAD_DISABLED = 0, 1, 3

CSS = """@page {
  size: A4;
  margin: 25mm 22mm 28mm 22mm;
  @bottom-left { width: 85%%; content: "%(footer_left)s"; font: 7.5pt/1.3 sans-serif; color: #444; }
  @bottom-right { width: 15%%; white-space: nowrap; content: counter(page) " / " counter(pages); font: 7.5pt sans-serif; color: #444; }
}
html { font: 11pt/1.5 "Iowan Old Style", Palatino, Georgia, serif; color: #111; }
h1 { font-size: 20pt; line-height: 1.2; margin: 0 0 6mm; }
h2 { font-size: 14pt; margin-top: 8mm; }
h3 { font-size: 12pt; }
blockquote { margin-left: 0; padding-left: 4mm; border-left: 0.6pt solid #888; }
code { font-size: 9pt; }
a { color: inherit; }
.oz-meta { font: 8.5pt/1.4 sans-serif; color: #333; border-bottom: 0.5pt solid #999; padding-bottom: 3mm; margin-bottom: 6mm; }
"""


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def md_h1(text):
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return None


def css_escape(s):
    return s.replace("\\", "\\\\").replace('"', '\\"')


def build_tags(args, file_name, content_type, md_hash, file_hash):
    tags = [
        ("App-Name", DEFAULTS["app"]),
        ("Title", args.title),
        ("File-Name", file_name),
        ("Author", args.author),
        ("ORCID", args.orcid),
        ("SHA-256", md_hash),
        ("File-SHA-256", file_hash),
    ]
    if args.source:
        tags.append(("Source", args.source))
    tags += [("Series", args.series), ("Version", args.version), ("Content-Type", content_type)]
    if args.previous:
        tags.append(("Previous-SHA-256", args.previous))
    if args.previous_tx:
        tags.append(("Previous-TX-ID", args.previous_tx))
    if args.lang:
        tags.append(("Language", args.lang))
    return [{"name": k, "value": v} for k, v in tags]


def write_new(path, data: bytes):
    """Stvara datoteku; odbija prepisati postojeću."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o644)
    with os.fdopen(fd, "wb") as f:
        f.write(data)


def pdf_tools():
    pandoc = shutil.which("pandoc")
    weasy = shutil.which("weasyprint")
    return pandoc, weasy


def make_pdf(md_path, out_pdf, workdir, args, md_hash):
    pandoc, weasy = pdf_tools()
    if not pandoc or not weasy:
        missing = [n for n, p in (("pandoc", pandoc), ("weasyprint", weasy)) if not p]
        return False, "PDF nije izrađen: nedostaje " + ", ".join(missing) + " (vidi CONTRIBUTING.md)"
    lang = args.lang or DEFAULT_LANG
    labels = LANGS[lang]
    footer = f"{args.author} · ORCID {args.orcid} · SHA-256 (Markdown) {md_hash}"
    css_path = os.path.join(workdir, "pdf.css")
    write_new(css_path, (CSS % {"footer_left": css_escape(footer)}).encode("utf-8"))
    meta = (f'<div class="oz-meta">{html.escape(args.author)} · ORCID '
            f'{html.escape(args.orcid)} · {html.escape(args.series)} · {labels["version"]} {html.escape(args.version)}<br>'
            f'{labels["md_hash"]}: {md_hash}</div>')
    meta_path = os.path.join(workdir, "pdf-zaglavlje.html")
    write_new(meta_path, meta.encode("utf-8"))
    if os.path.exists(out_pdf):
        return False, f"PDF nije izrađen: {out_pdf} već postoji"
    cmd = [pandoc, md_path, "--from", "markdown", "--to", "html5", "--standalone",
           "--pdf-engine", weasy, "--css", css_path, "--include-before-body", meta_path,
           "--metadata", f"title={args.title}", "--metadata", f"lang={lang}", "-V", "title=",
           "-o", out_pdf]
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300)
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, f"PDF nije izrađen: {e}"
    if p.returncode != 0 or not os.path.isfile(out_pdf):
        return False, "PDF nije izrađen: " + p.stderr.decode("utf-8", "replace")[-400:]
    return True, "PDF izrađen (A4, ORCID i SHA-256 u podnožju)"


def parse_args(argv):
    p = argparse.ArgumentParser(prog="python scripts/prepare-record",
                                description="Lokalna priprema novog zapisa. Upload je u ovoj verziji onemogućen.")
    p.add_argument("markdown", help="putanja do Markdown eseja")
    p.add_argument("--title", help="naslov (zadano: naslov H1 iz Markdowna)")
    p.add_argument("--author", default=DEFAULTS["author"])
    p.add_argument("--orcid", default=DEFAULTS["orcid"])
    p.add_argument("--series", help="naziv serije (zadano: prema jeziku)")
    p.add_argument("--lang", choices=sorted(LANGS),
                   help="jezik zapisa: natpisi i jezik PDF-a, naziv serije i oznaka Language "
                        "(zadano: hr, bez oznake Language)")
    p.add_argument("--version", default=DEFAULTS["version"])
    p.add_argument("--source", help="URL izvornika (npr. Substack)")
    p.add_argument("--previous", help="SHA-256 prethodne verzije (ispravak ili prijevod)")
    p.add_argument("--previous-tx", help="Arweave Transaction ID prethodne verzije (oznaka Previous-TX-ID)")
    p.add_argument("--out", help="nova izlazna mapa (zadano: priprema/<naziv>)")
    p.add_argument("--no-pdf", action="store_true", help="preskoči izradu PDF-a")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", default=True, help="zadano i jedino: samo lokalna priprema")
    mode.add_argument("--execute", action="store_true", help="upload (onemogućen u ovoj verziji)")
    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(argv if argv is not None else sys.argv[1:])
    out = sys.stdout
    if args.execute:
        sys.stderr.write("Upload je u ovoj verziji onemogućen. Alat radi samo lokalnu pripremu (--dry-run); "
                         "ništa nije poslano.\n")
        return EXIT_UPLOAD_DISABLED
    md_path = os.path.abspath(args.markdown)
    if not os.path.isfile(md_path) or not md_path.endswith(".md"):
        sys.stderr.write(f"Datoteka ne postoji ili nije .md: {args.markdown}\n")
        return EXIT_ERR
    if args.previous and not re.fullmatch(r"[0-9a-f]{64}", args.previous):
        sys.stderr.write("--previous mora biti SHA-256 (64 heksadecimalna znaka)\n")
        return EXIT_ERR
    if args.previous_tx and not re.fullmatch(r"[A-Za-z0-9_-]{43}", args.previous_tx):
        sys.stderr.write("--previous-tx mora biti Arweave Transaction ID (43 znaka base64url)\n")
        return EXIT_ERR
    args.series = args.series or LANGS[args.lang or DEFAULT_LANG]["series"]
    with open(md_path, "rb") as f:
        md_bytes = f.read()
    try:
        text = md_bytes.decode("utf-8")
    except UnicodeDecodeError:
        sys.stderr.write("Markdown nije u UTF-8 kodiranju\n")
        return EXIT_ERR
    args.title = args.title or md_h1(text)
    if not args.title:
        sys.stderr.write("Naslov nije zadan (--title) i Markdown nema naslov H1\n")
        return EXIT_ERR
    stem = os.path.basename(md_path)[:-3]
    out_dir = os.path.abspath(args.out or os.path.join(ROOT, "priprema", stem))
    if os.path.exists(out_dir):
        sys.stderr.write(f"Izlazna mapa već postoji; alat ne prepisuje datoteke: {out_dir}\n")
        return EXIT_ERR
    os.makedirs(out_dir)

    md_hash = sha256_bytes(md_bytes)
    md_name = os.path.basename(md_path)
    pdf_name = stem + ".pdf"
    pdf_path = os.path.join(out_dir, pdf_name)

    if args.no_pdf:
        pdf_ok, pdf_msg = False, "PDF preskočen (--no-pdf)"
    else:
        pdf_ok, pdf_msg = make_pdf(md_path, pdf_path, out_dir, args, md_hash)

    files = [{"datoteka": md_name, "velicina_b": len(md_bytes), "sha256": md_hash,
              "oznake": build_tags(args, md_name, "text/markdown; charset=utf-8", md_hash, md_hash)}]
    if pdf_ok:
        with open(pdf_path, "rb") as f:
            pdf_bytes = f.read()
        ph = sha256_bytes(pdf_bytes)
        files.append({"datoteka": pdf_name, "velicina_b": len(pdf_bytes), "sha256": ph,
                      "oznake": build_tags(args, pdf_name, "application/pdf", md_hash, ph)})
    manifest = {
        "nacin": "dry-run",
        "upload": "onemogućen u ovoj verziji",
        "naslov": args.title,
        "izvor": md_path,
        "pdf": pdf_msg,
        "prethodni_sha256": args.previous,
        "datoteke": files,
    }
    if args.previous_tx:
        manifest["prethodni_tx_id"] = args.previous_tx
    if args.lang:
        manifest["jezik"] = args.lang
    write_new(os.path.join(out_dir, "manifest.json"),
              (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    rows = "\n".join(
        f"| `{x['datoteka']}` | {x['velicina_b']:,} B | `{x['sha256']}` | (nakon objave) | (nakon objave) |"
        .replace(",", ".") for x in files)
    write_new(os.path.join(out_dir, "arweave-retci.md"),
              ("Prijedlog redaka za tablicu u ARWEAVE.md (Transaction ID upisuje se nakon objave):\n\n" + rows + "\n")
              .encode("utf-8"))

    lines = [f"Priprema zapisa (dry-run): {md_name}",
             f"  naslov:   {args.title}",
             f"  SHA-256:  {md_hash}",
             f"  veličina: {len(md_bytes):,} B".replace(",", "."),
             f"  {pdf_msg}",
             f"  izlaz:    {out_dir}",
             "Upload nije izvršen; u ovoj verziji je onemogućen."]
    out.write("\n".join(lines) + "\n")
    return EXIT_OK
