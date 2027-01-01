# Buduće verzije zapisa

Popis planiranih verzija. Arhivirani zapisi iz `ARWEAVE.md` ostaju nepromijenjeni; svaka nova verzija je nova datoteka s retkom `Prethodni SHA-256: <hash>` koji upućuje na zapis koji ispravlja ili prevodi. `python scripts/verify --immutability-base <rev>` provjerava da referenca postoji u arhivi.

| Verzija | Planirana datoteka | Vrsta | Prethodni SHA-256 | Izvor zahtjeva | Stanje |
| --- | --- | --- | --- | --- | --- |
| 0.2 | `slijepa-proba-v02.md` + `.pdf` | ispravak | `0712aaaaada2fc273090528b8ab9c749737d51129dfe61ceabe03f232ff9bc68` | prigovori u `RECENZIJE.md` (recenzije 2 i 3): prijelaz od §202 do stavke, prikaz igre imitacije, formulacija o watermarku, bibliografija | planirano |
| 0.1-en | `slijepa-proba-en.md` + `.pdf` | prijevod (engleski) | `0712aaaaada2fc273090528b8ab9c749737d51129dfe61ceabe03f232ff9bc68` | `specifikacija-v01.md`, početni opseg: hrvatska i engleska verzija | planirano |
| 0.1.1 | `specifikacija-v011.md` | ispravak | `c4a7fbce7b1eac2435d833d43d0f4d888f68dac8a73f81cf428a30355354ff27` | ostaci izvoza u `specifikacija-v01.md` (doslovni `\n`, završni Notionov zapis) | planirano |
| — | naslov eseja | odluka | `0712aaaaada2fc273090528b8ab9c749737d51129dfe61ceabe03f232ff9bc68` | naslov u oznaci `Title` i zapisima („… i granica testa”) razlikuje se od naslova H1 i PDF-a („… i ono što test ne može izmjeriti”) | odlučeno 1. siječnja 2027.: „Slijepa proba: Turing, Wittgenstein i granica testa” |

Nova verzija dobiva vlastiti redak u tablici `ARWEAVE.md` nakon objave; postojeći retci se ne mijenjaju.

## Odluka o naslovu eseja

- Datum: 1. siječnja 2027.
- Odlučio: Nikola Čelan
- Konačni naslov: „Slijepa proba: Turing, Wittgenstein i granica testa”

Arhivirane datoteke `slijepa-proba.md` i `slijepa-proba.pdf` ostaju nepromijenjene i zadržavaju raniji naslov „Slijepa proba: Turing, Wittgenstein i ono što test ne može izmjeriti”. `scripts/verify` tu razliku i dalje prijavljuje kao UPOZORENJE. Konačni naslov primjenjuje se u naslovu H1 i metapodacima PDF-a od sljedeće verzije eseja.
