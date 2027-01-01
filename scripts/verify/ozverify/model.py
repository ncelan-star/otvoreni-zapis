"""Model rezultata provjere."""
from dataclasses import dataclass, field, asdict
from typing import List, Optional

PROLAZ = "PROLAZ"
PAD = "PAD"
UPOZORENJE = "UPOZORENJE"
NEPROVJERENO = "NEPROVJERENO"


@dataclass
class Result:
    subject: str            # datoteka ili predmet provjere
    check: str              # naziv provjere
    status: str
    expected: Optional[str] = None
    actual: Optional[str] = None
    note: Optional[str] = None
    group: str = "lokalno"  # lokalno | povijest | arweave | struktura | nepromjenjivost | atestacije | intervencije
    required: bool = True   # NEPROVJERENO s required=False ne utječe na izlazni kod

    def to_dict(self):
        return asdict(self)


@dataclass
class Report:
    results: List[Result] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)
    arweave_checked: bool = False

    def add(self, *args, **kwargs):
        r = Result(*args, **kwargs)
        self.results.append(r)
        return r

    def extend(self, results):
        self.results.extend(results)

    def counts(self):
        c = {PROLAZ: 0, PAD: 0, UPOZORENJE: 0, NEPROVJERENO: 0}
        for r in self.results:
            c[r.status] += 1
        return c

    def overall(self, strict=False):
        """Vraća (status, ok). ok je True samo ako su sve tražene provjere prošle."""
        failed = any(r.status == PAD for r in self.results)
        unchecked = any(r.status == NEPROVJERENO and r.required for r in self.results)
        warned = any(r.status == UPOZORENJE for r in self.results)
        if failed or (strict and warned):
            return PAD, False
        if unchecked:
            return NEPROVJERENO, False
        if warned:
            return "PROLAZ S UPOZORENJIMA", True
        return PROLAZ, True
