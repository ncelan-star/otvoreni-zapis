import argparse
import io
import os
import sys

from .local import Context, check_local
from .history import check_history
from .structure import check_reviews, check_attestations
from .immutability import check_immutability
from .interventions import check_interventions
from .arweave import Client, check_arweave, urllib_fetcher, GATEWAY, TIMEOUT, RETRIES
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
    p.add_argument("--gateway", default=GATEWAY, help="Arweave gateway (zadano: https://arweave.net)")
    p.add_argument("--timeout", type=float, default=TIMEOUT, help="vremensko ograničenje zahtjeva u sekundama")
    p.add_argument("--retries", type=int, default=RETRIES, help="najveći broj pokušaja po zahtjevu")
    p.add_argument("--backoff", type=float, default=1.0, help="početna pauza između pokušaja u sekundama")
    p.add_argument("--immutability-base", metavar="REV",
                   help="provjeri nepromjenjivost arhiviranih zapisa prema osnovnoj reviziji (npr. origin/main)")
    p.add_argument("--immutability-head", metavar="REV", default="HEAD", help="nova revizija (zadano: HEAD)")
    p.add_argument("--no-history", action="store_true", help="preskoči provjeru ranijih Git verzija")
    return p


def run(args, fetcher=None) -> Report:
    rep = Report()
    root = os.path.abspath(args.root)
    ctx = Context(root)
    rep.extend(check_local(ctx))
    rep.extend(check_reviews(ctx))
    rep.extend(check_attestations(ctx))
    rep.extend(check_interventions(ctx))
    if args.immutability_base is not None:
        rep.extend(check_immutability(root, args.immutability_base, args.immutability_head))
    if args.no_history:
        rep.notes.append("Git povijest nije pregledana (--no-history).")
    else:
        rep.extend(check_history(ctx))
    if args.offline:
        rep.notes.append("Arweave nije provjeravan (--offline): potvrda u bloku, dostupnost sadržaja i oznake "
                         "nisu utvrđeni.")
    else:
        client = Client(fetcher or urllib_fetcher(args.timeout), gateway=args.gateway,
                        retries=max(1, args.retries), backoff=max(0.0, args.backoff))
        aw = check_arweave(ctx, client)
        rep.extend(aw)
        rep.arweave_checked = not any(r.status == "NEPROVJERENO" for r in aw)
        if not rep.arweave_checked:
            rep.notes.append("Arweave provjera nije dovršena: dio zahtjeva nije uspio (vidi NEPROVJERENO).")
    return rep


def main(argv=None, fetcher=None) -> int:
    args = build_parser().parse_args(argv)
    rep = run(args, fetcher)
    out = render_json(rep, args.strict) if args.json else render_text(rep, args.strict)
    stream = sys.stdout
    try:
        stream.buffer.write(out.encode("utf-8"))
        stream.flush()
    except AttributeError:
        stream.write(out)
    _, ok = rep.overall(args.strict)
    return 0 if ok else 1
