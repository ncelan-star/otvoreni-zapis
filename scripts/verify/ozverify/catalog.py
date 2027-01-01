"""Čitanje kataloga stranice (site/src/zapisi.json), izvora metapodataka po eseju."""
import json
import os
from typing import List, Optional

CATALOG = "site/src/zapisi.json"


def load_catalog(root: str) -> Optional[List[dict]]:
    """Vraća zapise s nazivom serije ili None ako katalog ne postoji.

    Neispravan katalog diže ValueError.
    """
    path = os.path.join(root, *CATALOG.split("/"))
    if not os.path.isfile(path):
        return None
    with open(path, "rb") as f:
        doc = json.loads(f.read().decode("utf-8"))
    try:
        series = doc["serije"]
        out = []
        for z in doc["zapisi"]:
            z = dict(z)
            z["serija_naziv"] = series[z["serija"]]["naziv"]
            z["markdown"], z["pdf"], z["naslov"], z["izvornik"], z["autor"], z["orcid"]
            z["recenzije"] = review_files(z)
            out.append(z)
    except (KeyError, TypeError) as e:
        raise ValueError(f"nedostaje ili je neispravno polje {e}")
    return out


def review_files(item: dict) -> List[str]:
    value = item.get("recenzije") or []
    return [value] if isinstance(value, str) else list(value)
