"""Provjera ranijih Git verzija ARWEAVE.md i RECENZIJE.md.

Razlike u starim commitovima prijavljuju se kao UPOZORENJE s oznakom commita.
"""
from typing import List

from . import records
from .gitutil import is_repo, is_shallow, commits_touching, show, git
from .local import Context, check_claim, ARWEAVE, RECENZIJE
from .model import Result, PROLAZ, UPOZORENJE

FILES = (ARWEAVE, RECENZIJE)


def check_history(ctx: Context) -> List[Result]:
    out: List[Result] = []
    if not is_repo(ctx.root):
        out.append(Result("Git povijest", "dostupnost", UPOZORENJE, "Git repozitorij", "nije pronađen",
                          note="povijest nije pregledana", group="povijest"))
        return out
    if is_shallow(ctx.root):
        out.append(Result("Git povijest", "dubina", UPOZORENJE, "cijela povijest", "plitki klon",
                          note="stari commitovi možda nedostaju; u CI-ju koristi fetch-depth: 0", group="povijest"))
    for path in FILES:
        current = None
        try:
            with open(ctx.path(path), "rb") as f:
                current = f.read()
        except OSError:
            pass
        commits = commits_touching(ctx.root, path)
        if not commits:
            out.append(Result(path, "ranije verzije", UPOZORENJE, "barem jedan commit", "nema commitova",
                              group="povijest"))
            continue
        examined = 0
        for c in commits:
            blob = show(ctx.root, c, path)
            if blob is None or blob == current:
                continue  # izbrisano u tom commitu ili isto kao trenutačno
            examined += 1
            short = c[:7]
            subject = (git(ctx.root, "log", "-1", "--format=%s", c) or "").strip()
            text = blob.decode("utf-8", "replace")
            claims = records.review_hash_claims(text) if path == RECENZIJE else \
                records.extract_claims(text, ctx.known_files)
            n_diff = 0
            for cl in claims:
                if cl.file not in ctx.known_files:
                    continue
                r = check_claim(ctx, cl, path, group="povijest", mismatch_status=UPOZORENJE,
                                label_suffix=f" @ {short}")
                if r is None:
                    continue
                if r.status == UPOZORENJE:
                    r.note = f"commit {short} ({subject}); redak: {cl.line[:160]}"
                    n_diff += 1
                    out.append(r)
                elif r.status != PROLAZ:
                    r.note = f"commit {short}"
                    out.append(r)
            if n_diff == 0:
                out.append(Result(path, f"verzija @ {short}", PROLAZ, "bez razlika prema datotekama",
                                  f"{len(claims)} tvrdnji provjereno", note=subject, group="povijest"))
        if examined == 0:
            out.append(Result(path, "ranije verzije", PROLAZ, "—", "nema ranijih verzija različitih od trenutačne",
                              group="povijest"))
    return out
