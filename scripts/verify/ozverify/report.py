import json

from .model import Report

GROUP_TITLES = {
    "lokalno": "Lokalne datoteke",
    "naslovi": "Naslovi eseja",
    "izvoz": "Ostaci izvoza",
    "povijest": "Git povijest",
    "arweave": "Arweave (mreža)",
    "struktura": "Struktura RECENZIJE.md",
    "atestacije": "Atestacije",
    "nepromjenjivost": "Nepromjenjivost zapisa",
    "intervencije": "Evidencija intervencija",
}


def render_text(rep: Report, strict=False) -> str:
    lines = ["Otvoreni zapis — provjera", ""]
    groups = []
    for r in rep.results:
        if r.group not in groups:
            groups.append(r.group)
    for g in groups:
        lines.append(f"== {GROUP_TITLES.get(g, g)} ==")
        for r in rep.results:
            if r.group != g:
                continue
            lines.append(f"[{r.status}] {r.subject} — {r.check}")
            if r.expected is not None:
                lines.append(f"    očekivano: {r.expected}")
            if r.actual is not None:
                lines.append(f"    stvarno:   {r.actual}")
            if r.note:
                lines.append(f"    napomena:  {r.note}")
        lines.append("")
    for n in rep.notes:
        lines.append(f"NAPOMENA: {n}")
    c = rep.counts()
    status, ok = rep.overall(strict)
    lines.append("")
    lines.append(f"Ukupno: PROLAZ {c['PROLAZ']}, PAD {c['PAD']}, UPOZORENJE {c['UPOZORENJE']}, "
                 f"NEPROVJERENO {c['NEPROVJERENO']}")
    if strict:
        lines.append("Način --strict: upozorenja daju pad.")
    lines.append("Arweave: provjeren preko mreže." if rep.arweave_checked else "Arweave: NIJE PROVJEREN (ili provjera nije dovršena).")
    lines.append(f"UKUPNI REZULTAT: {status}")
    return "\n".join(lines) + "\n"


def render_json(rep: Report, strict=False) -> str:
    status, ok = rep.overall(strict)
    return json.dumps({
        "rezultat": status,
        "uspjeh": ok,
        "strict": strict,
        "arweave_provjeren": rep.arweave_checked,
        "brojevi": rep.counts(),
        "napomene": rep.notes,
        "provjere": [r.to_dict() for r in rep.results],
    }, ensure_ascii=False, indent=2) + "\n"
