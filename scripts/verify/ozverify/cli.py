import argparse
import io
import os
import sys

from .local import Context, check_local
from .history import check_history
from .model import Report
from .report import render_text, render_json

DEFAULT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))


def build_parser():
    p = argparse.ArgumentParser(
        prog="python scripts/verify",
        description="Provjera zapisa projekta Otvoreni zapis. Alat samo čita podatke.")
    p.add_argument("--root", default=DEFAULT_ROOT, help="korijen repozitorija (zadano: korijen ovog repozitorija)")
    p.add_argument("--json", action="store_true", help="ispis u JSON formatu")
    p.add_argument("--strict", action="store_true", help="upozorenja daju pad")
    p.add_argument("--offline", action="store_true", help="bez mrežne provjere Arweavea")
    p.add_argument("--no-history", action="store_true", help="preskoči provjeru ranijih Git verzija")
    return p


def run(args) -> Report:
    rep = Report()
    root = os.path.abspath(args.root)
    ctx = Context(root)
    rep.extend(check_local(ctx))
    if args.no_history:
        rep.notes.append("Git povijest nije pregledana (--no-history).")
    else:
        rep.extend(check_history(ctx))
    return rep


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    rep = run(args)
    out = render_json(rep, args.strict) if args.json else render_text(rep, args.strict)
    stream = sys.stdout
    try:
        stream.buffer.write(out.encode("utf-8"))
        stream.flush()
    except AttributeError:
        stream.write(out)
    _, ok = rep.overall(args.strict)
    return 0 if ok else 1
