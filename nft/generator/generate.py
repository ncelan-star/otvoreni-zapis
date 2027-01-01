"""Generator referentnih metapodataka i SVG slika autorskih primjeraka.

Izlaz je istog sadržaja kao tokenURI ugovora SlijepaProbaPrimjerci (na lancu).
Služi za pregled i provjeru; ništa ne šalje na mrežu.

Uporaba: python nft/generator/generate.py [--count N] [--max-supply M] [--out DIR]
"""
import argparse
import base64
import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

TITLE = "Slijepa proba: Turing, Wittgenstein i granica testa"
AUTHOR = "Nikola Čelan"
ORCID = "https://orcid.org/0009-0001-6517-5376"
AR_ID = "KwOW73YHzlECgXdWLeKBxoC72Sc5IyipAfj5IFGPa0U"
ARWEAVE_URI = f"ar://{AR_ID}"
ARWEAVE_GATEWAY = f"https://arweave.net/{AR_ID}"
SHA256_MD = "0712aaaaada2fc273090528b8ab9c749737d51129dfe61ceabe03f232ff9bc68"
SHA256_PDF = "e399f3c6baa08432eb60bdc8ba68e0858001f7a8a0f7b1c7b33ecc648241f176"
ARCHIVED = {"slijepa-proba.md": SHA256_MD, "slijepa-proba.pdf": SHA256_PDF}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def check_hashes(repo=REPO):
    """Vraća popis neslaganja; prazan popis znači da se hashevi podudaraju."""
    errors = []
    for name, expected in ARCHIVED.items():
        path = Path(repo) / name
        if not path.is_file():
            errors.append(f"{name}: datoteka ne postoji")
            continue
        actual = sha256_file(path)
        if actual != expected:
            errors.append(f"{name}: očekivano {expected}, izračunato {actual}")
    return errors


def svg(n, max_supply):
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 800" width="600" height="800">'
        '<rect width="600" height="800" fill="#f5f1e8"/><rect x="30" y="30" width="540" height="740" fill="none" stroke="#1a1a1a" stroke-width="2"/>'
        '<g font-family="Georgia,serif" fill="#1a1a1a" text-anchor="middle">'
        '<text x="300" y="250" font-size="44">Slijepa proba</text>'
        '<text x="300" y="300" font-size="22">Turing, Wittgenstein i granica testa</text>'
        f'<text x="300" y="380" font-size="24">{AUTHOR}</text>'
        f'<text x="300" y="560" font-size="30">Primjerak {n} od {max_supply}</text>'
        '<text x="300" y="610" font-size="18" letter-spacing="3">AUTORSKI PRIMJERAK</text>'
        f'<text x="300" y="730" font-size="11" font-family="monospace">SHA-256 MD {SHA256_MD}</text>'
        "</g></svg>"
    )


def metadata(n, max_supply):
    if not 1 <= n <= max_supply:
        raise ValueError(f"broj primjerka {n} izvan serije 1..{max_supply}")
    image = "data:image/svg+xml;base64," + base64.b64encode(svg(n, max_supply).encode()).decode()
    return {
        "name": f"{TITLE} - Primjerak {n}",
        "description": f"Autorski primjerak {n} od {max_supply} eseja {TITLE}. Arhivirani zapis: {ARWEAVE_URI}",
        "image": image,
        "external_url": ARWEAVE_GATEWAY,
        "title": TITLE,
        "author": AUTHOR,
        "orcid": ORCID,
        "arweave": ARWEAVE_URI,
        "arweave_gateway": ARWEAVE_GATEWAY,
        "sha256_markdown": SHA256_MD,
        "sha256_pdf": SHA256_PDF,
        "edition": f"Primjerak {n} od {max_supply}",
        "attributes": [
            {"trait_type": "Primjerak", "value": n, "max_value": max_supply},
            {"trait_type": "Autor", "value": AUTHOR},
            {"trait_type": "Vrsta", "value": "Autorski primjerak"},
        ],
    }


def generate(out, count, max_supply, repo=REPO):
    errors = check_hashes(repo)
    if errors:
        raise SystemExit("Hashevi se ne podudaraju:\n" + "\n".join(errors))
    if count > max_supply:
        raise SystemExit("count ne smije biti veći od max-supply")
    out = Path(out)
    (out / "images").mkdir(parents=True, exist_ok=True)
    for n in range(1, count + 1):
        (out / f"{n}.json").write_text(
            json.dumps(metadata(n, max_supply), ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        (out / "images" / f"{n}.svg").write_text(svg(n, max_supply) + "\n", encoding="utf-8", newline="\n")
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--count", type=int, default=1)
    p.add_argument("--max-supply", type=int, default=100)
    p.add_argument("--out", default=str(REPO / "nft" / "metadata"))
    a = p.parse_args(argv)
    generate(a.out, a.count, a.max_supply)
    print(f"Hashevi provjereni; zapisano {a.count} primjeraka u {a.out}")


if __name__ == "__main__":
    sys.exit(main())
