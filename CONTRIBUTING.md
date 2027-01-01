# Doprinos i korištenje

Upute za provjeru zapisa, lokalni pregled stranice i dodavanje novih zapisa. Postojeće datoteke zapisa (`ARWEAVE.md`, `PRAVILNIK.md`, `README.md`, `RECENZIJE.md`, `slijepa-proba.md`, `slijepa-proba.pdf`, `specifikacija-v01.md`) ne mijenjaju se. Ispravci i prijevodi dodaju se kao nove datoteke.

## Sadržaj repozitorija

| Putanja | Namjena |
| --- | --- |
| `provjeri.py` | ulaz u provjeru iz korijena; prosljeđuje argumente i izlazni kod alatu `scripts/verify` |
| `scripts/verify/` | provjera zapisa (Python 3.8+, samo standardna biblioteka), testovi i JSON sheme |
| `scripts/prepare-record/` | lokalna priprema novog zapisa, samo `--dry-run` (Python, PDF preko pandoca i WeasyPrinta) |
| `site/` | statička stranica (Astro) |
| `atestacije/` | buduće atestacije EAS i Nostr NIP-32 |
| `INTERVENCIJE.md` | javni zapisnik intervencija |
| `VERZIJE.md` | popis planiranih verzija |
| `RECENZIJE-slijepa-proba.md` | nove recenzije prvog eseja, od broja 4 |

## Provjera zapisa

Potreban je Python 3.8 ili noviji i Git. Alat samo čita datoteke i ne mijenja ništa.

```sh
python provjeri.py                 # lokalno + Git povijest + Arweave (mreža)
python scripts/verify              # isto, izravno (macOS, Linux, Windows)
python scripts/verify --offline    # bez mreže; rezultat navodi da Arweave nije provjeravan
python scripts/verify --no-history # bez pregleda ranijih verzija ARWEAVE.md i RECENZIJE.md
python scripts/verify --json       # strojno čitljiv ispis
python scripts/verify --strict     # upozorenja daju pad
python scripts/verify --offline --immutability-base origin/main   # nepromjenjivost prema osnovnoj grani
```

Na Windowsu umjesto `python` može stajati `py`. Datoteka `.gitattributes` isključuje pretvorbu završetaka redaka, pa Git na Windowsu ne mijenja bajtove zapisa pri checkoutu. Klon napravljen prije te postavke osvježi naredbom `git rm --cached -r -q . && git reset --hard`.

Ostale opcije: `--root <mapa>` (drugi korijen), `--gateway <url>`, `--timeout <s>` (zadano 20), `--retries <n>` (zadano 3), `--backoff <s>` (zadano 1), `--immutability-head <rev>`.

### Što se provjerava

1. Lokalne datoteke: za svaki redak tablice u `ARWEAVE.md` SHA-256 izvornih bajtova (bez normalizacije), veličina u bajtovima i postojanje datoteke. `slijepa-proba.md` i `slijepa-proba.pdf` moraju biti u tablici. Broj stranica PDF-a provjerava se kad je naveden; čita se iz strukture PDF-a standardnom bibliotekom, a ako struktura nije čitljiva, provjera se prijavljuje kao NEPROVJERENO.
2. Hashovi u `RECENZIJE.md` i `PRAVILNIK.md` prema stvarnim datotekama. `RECENZIJE.md` navodi samo hash Markdowna; hash PDF-a ispisuje se kao „nije naveden”.
3. Git povijest: ranije verzije `ARWEAVE.md` i `RECENZIJE.md`. Razlika u starom commitu je UPOZORENJE s oznakom commita; razlika u trenutačnom zapisu je PAD. Plitki klon ili izostanak Gita daje upozorenje.
4. Naslovi eseja u zapisima i ostaci izvoza u `specifikacija-v01.md` (upozorenja).
5. Arweave (mreža): potvrda u bloku preko javnog GraphQL-a (`block.height`) ili `/tx/<ID>/status` kad vrati 200; preuzeti sadržaj s `https://arweave.net/<ID>` i njegov SHA-256 prema `ARWEAVE.md` i lokalnoj datoteci; oznake `File-Name`, `File-SHA-256`, `SHA-256` (hash Markdowna eseja), `Title` i ostale iz `ARWEAVE.md`; adresa potpisnika. Oznake prvog eseja uspoređuju se s `ARWEAVE.md`. Za ostale eseje `SHA-256` dolazi iz vlastitog retka Markdowna u tablici, a `Source`, `Title`, autor, ORCID, serija i verzija iz `site/src/zapisi.json`. Zapis koji nije u katalogu daje NEPROVJERENO.
6. Struktura `RECENZIJE.md`: prva recenzija ima operatera, model i datum u zaglavlju, ostale popis polja `Operator`, `Model`, `Datum`, `Hash zapisa (SHA-256)`. Datoteke `RECENZIJE-*.md` moraju biti u katalogu, navesti hash zapisa u zaglavlju i nastaviti numeraciju recenzija istog zapisa.
7. Atestacije u `atestacije/` prema shemama u `scripts/verify/schemas/`. Provjerava se struktura i veza s hashom; kriptografski potpis se ne provjerava i rezultat to navodi.
8. `INTERVENCIJE.md` prema shemi `scripts/verify/schemas/intervencija.schema.json`.
9. Nepromjenjivost (uz `--immutability-base`): izmjena, brisanje ili preimenovanje datoteke iz tablice `ARWEAVE.md` daje PAD; retci tablice u `ARWEAVE.md` i `INTERVENCIJE.md` moraju ostati sačuvani; raniji JSON unosi u `INTERVENCIJE.md` moraju ostati doslovno isti i istim redom; nearhivirane datoteke `RECENZIJE-*.md` dopunjavaju se samo na kraju; nova datoteka s retkom `Prethodni SHA-256: <hash>` ili `Previous SHA-256: <hash>` mora upućivati na arhivirani hash.

### Tumačenje rezultata

| Oznaka | Značenje |
| --- | --- |
| PROLAZ | očekivana i stvarna vrijednost se podudaraju |
| PAD | razlika u trenutačnom zapisu, datoteka nedostaje ili je struktura neispravna |
| UPOZORENJE | razlika u starom commitu, razlika u naslovima, ostaci izvoza ili plitka povijest; uz `--strict` daje pad |
| NEPROVJERENO | provjera nije izvršena (mrežna pogreška, nečitljiva struktura PDF-a, podatak nije naveden) |

Svaki redak ispisa navodi očekivanu i stvarnu vrijednost. Ukupni rezultat je `PROLAZ`, `PROLAZ S UPOZORENJIMA`, `NEPROVJERENO` ili `PAD`.

Izlazni kod je 0 samo ako su sve tražene provjere prošle. NEPROVJERENO kod obavezne provjere (npr. Arweave bez mreže bez `--offline`) daje izlazni kod 1. Informativne stavke (hash PDF-a koji `RECENZIJE.md` ne navodi, kriptografski potpis koji ova verzija ne provjerava) ne mijenjaju izlazni kod.

Potvrda u bloku i dostupnost sadržaja su zasebne stavke. Sadržaj može biti dostupan preko gatewaya prije nego što je transakcija u bloku; ukupni prolaz zahtijeva oboje.

### Testovi

```sh
python -m unittest discover -s scripts/verify/tests -t scripts/verify/tests -v
```

Testovi rade nad privremenim kopijama i lažnim mrežnim odgovorima; izvorne datoteke se ne diraju, a test to provjerava usporedbom hashova prije i poslije.

### CI

`.github/workflows/ci.yml` na svakom pushu i PR-u pokreće offline provjeru i testove na Linuxu, macOS-u i Windowsu, provjeru nepromjenjivosti (prema osnovnoj grani PR-a, odnosno prethodnom commitu kod pusha) te testove i build stranice. Mrežna Arweave provjera je zaseban posao koji se pokreće ručno (Actions → CI → Run workflow). Workflow ima samo prava čitanja i ne postavlja stranicu.

## Lokalni pregled stranice

Potreban je Node.js 22.23.4 ili noviji. Stranica koristi Astro 7. Polje `overrides` u `site/package.json` podiže neizravne ovisnosti `domutils`, `css-select` i `css-what` na verzije bez poznatih ranjivosti; može se ukloniti kad ih `svgo` sam podigne. Stanje provjerava `npm audit`.

```sh
cd site
npm ci
npm run dev        # razvojni poslužitelj na http://localhost:4321
npm run build      # statički build u site/dist
npm run preview    # pregled gotovog builda
npm test           # testovi (nakon builda provjeravaju i dist)
```

Stranica pri buildu čita datoteke iz korijena repozitorija. Izvorne datoteke kopiraju se u `dist/datoteke/` bajt po bajt; gumb „Provjeri Markdown i PDF” na stranici zapisa preuzima ih i računa SHA-256 preko Web Crypto API-ja. Web Crypto radi na HTTPS-u i na `localhost`.

Stranica nema bazu, kolačiće, praćenje ni vanjske fontove. Tema prati postavku sustava; gumb „Tema” sprema izbor u `localStorage` preglednika.

### Odredište

Build za odredište postavlja se varijablama `SITE` i `BASE`:

```sh
SITE=https://zapis.nikolacelan.hr BASE=/ npm run build                      # vlastita domena ili Cloudflare Pages
SITE=https://ncelan-star.github.io BASE=/otvoreni-zapis/ npm run build      # GitHub Pages (projektna stranica)
```

Za Cloudflare Pages: korijenska mapa `site`, naredba `npm ci && npm run build`, izlazna mapa `dist`. Ova verzija ne sadrži deploy.

## Dodavanje drugog eseja serije

1. Pripremi esej naredbom `scripts/prepare-record` (vidi dolje) i pregledaj izlaz u `priprema/`.
2. Autor objavljuje datoteke na Arweave izvan ovog repozitorija.
3. U novom commitu dodaj Markdown i PDF u korijen te dopuni tablicu u `ARWEAVE.md` novim retcima (naziv, veličina u B, SHA-256, Transaction ID, poveznica). Postojeći retci ostaju nepromijenjeni.
4. U `site/src/zapisi.json` dodaj objekt u `zapisi`:

   ```json
   {
     "slug": "drugi-esej",
     "serija": "filozofija-ai",
     "redni_broj": 2,
     "naslov": "Naslov drugog eseja",
     "markdown": "drugi-esej.md",
     "pdf": "drugi-esej.pdf",
     "autor": "Nikola Čelan",
     "orcid": "0009-0001-6517-5376",
     "datum": "2027-01-31",
     "izvornik": "https://nikolacelan.substack.com/p/...",
     "verzija": "0.1",
     "recenzije": ["RECENZIJE-drugi-esej.md"],
     "popratni": []
   }
   ```

   Nova serija dodaje se u `serije` s ključem, nazivom i opisom.
5. Recenzije drugog eseja idu u zasebnu datoteku `RECENZIJE-drugi-esej.md` s istim zaglavljem kao `RECENZIJE-slijepa-proba.md`; numeracija počinje od 1. Format je opisan u odjeljku „Dodavanje recenzije”.
6. Pokreni `python scripts/verify --offline`, `npm run build` i `npm test`.

## Dodavanje recenzije

`RECENZIJE.md` je arhiviran i ne mijenja se. Nova recenzija prvog eseja dopisuje se na kraj datoteke `RECENZIJE-slijepa-proba.md`, sa sljedećim brojem:

```text
## Recenzija 4 — Ime recenzenta
- **ORCID:** 0000-0000-0000-0000
- **Datum:** 2027-01-31
- **Hash zapisa (SHA-256):** `0712aaaaada2fc273090528b8ab9c749737d51129dfe61ceabe03f232ff9bc68`

Tekst recenzije.
```

Strojna recenzija umjesto polja `ORCID` ima polja `Operator` i `Model`. Ranije recenzije u datoteci ne mijenjaju se. Kad se datoteka objavi na Arweaveu i upiše u tablicu u `ARWEAVE.md`, postaje arhivirani zapis: dodaj je u `popratni` u katalogu, a sljedeće recenzije idu u novu datoteku koju dodaješ na kraj popisa `recenzije`.

## Nova verzija postojećeg zapisa

Ispravak ili prijevod je nova datoteka (npr. `slijepa-proba-v02.md`, `blind-trial.md`) s retkom:

```text
Prethodni SHA-256: 0712aaaaada2fc273090528b8ab9c749737d51129dfe61ceabe03f232ff9bc68
```

U engleskom tekstu redak glasi `Previous SHA-256: <hash>`. Provjera prepoznaje oba oblika.

Stara datoteka i njezin redak u `ARWEAVE.md` ostaju nepromijenjeni. Nakon objave na Arweaveu nova verzija dobiva vlastiti redak u tablici, a unos u `VERZIJE.md` mijenja stanje. Provjera nepromjenjivosti u CI-ju odbija izmjenu, brisanje ili preimenovanje arhiviranih datoteka.

## Priprema novog zapisa

`scripts/prepare-record` radi samo lokalnu pripremu (`--dry-run` je zadani i jedini način). Ništa ne šalje na mrežu.

```sh
python scripts/prepare-record drugi-esej.md \
  --source https://nikolacelan.substack.com/p/... \
  --version 0.1
```

Alat:

1. računa SHA-256 i veličinu izvornih bajtova Markdowna,
2. izrađuje A4 PDF s autorom, ORCID-om i SHA-256 Markdowna u zaglavlju teksta i podnožju svake stranice,
3. sastavlja Arweave oznake prema `ARWEAVE.md` (`App-Name`, `Title`, `File-Name`, `Author`, `ORCID`, `SHA-256`, `File-SHA-256`, `Source`, `Series`, `Version`, `Content-Type`; uz dodatne opcije i `Previous-SHA-256`, `Previous-TX-ID` i `Language`, vidi dolje),
4. sprema `manifest.json`, `arweave-retci.md`, PDF i pomoćne datoteke u novu mapu `priprema/<naziv>/` (ili `--out <mapa>`).

Ako izlazna mapa postoji, alat prekida rad i ne prepisuje ništa. Mapa `priprema/` je u `.gitignore`. `--execute` prekida rad s izlaznim kodom 3 i porukom da je upload onemogućen. Ostale opcije: `--title`, `--author`, `--orcid`, `--series`, `--previous <sha256>`, `--previous-tx <ID>`, `--lang <hr|en>`, `--no-pdf`.

### Jezik i veza na prethodnu verziju

| Opcija | Arweave oznaka | Značenje |
| --- | --- | --- |
| `--lang hr` ili `--lang en` | `Language` | jezik zapisa; određuje i natpise u zaglavlju PDF-a, jezik PDF-a i naziv serije |
| `--previous <sha256>` | `Previous-SHA-256` | SHA-256 Markdowna prethodne verzije ili izvornika |
| `--previous-tx <ID>` | `Previous-TX-ID` | Arweave Transaction ID istog zapisa (43 znaka) |

Oznaka se dodaje samo kad je opcija navedena. Bez `--lang` PDF je na hrvatskom, a oznaka `Language` izostaje. `--series` ima prednost pred nazivom serije prema jeziku. Primjer za engleski prijevod:

```sh
python scripts/prepare-record nacrti/en/blind-trial.md --lang en --version 0.1-en \
  --source https://nikolacelan.substack.com/p/slijepa-proba-turing-wittgenstein \
  --previous 0712aaaaada2fc273090528b8ab9c749737d51129dfe61ceabe03f232ff9bc68 \
  --previous-tx KwOW73YHzlECgXdWLeKBxoC72Sc5IyipAfj5IFGPa0U
```

### Alati za PDF

PDF se izrađuje alatima [pandoc](https://pandoc.org/installing.html) (3.x) i [WeasyPrint](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html) (60 ili noviji):

```sh
# macOS
brew install pandoc weasyprint
# Debian/Ubuntu
sudo apt install pandoc weasyprint        # ili: pip install weasyprint
# Windows
winget install JohnMacFarlane.Pandoc
pip install weasyprint                    # uz GTK runtime prema uputama WeasyPrinta
```

Bez tih alata priprema završava bez PDF-a, a `manifest.json` navodi koji alat nedostaje. `scripts/verify` i dalje koristi samo standardnu biblioteku Pythona.

PDF koji izradi WeasyPrint sprema objekte u komprimirane tokove (`/ObjStm`). `scripts/verify` tada broj stranica prijavljuje kao NEPROVJERENO; veličina i SHA-256 provjeravaju se normalno.

Testovi: `python -m unittest discover -s scripts/prepare-record/tests -t scripts/prepare-record/tests -v` (test PDF-a preskače se ako alati nisu instalirani).

## Atestacije i intervencije

Unos `zakonsko_uklanjanje_iz_prikaza` s hashom Markdowna ili PDF-a eseja uklanja sa stranice tekst i obje datoteke za preuzimanje. Isto vrijedi za ostale zapise s vlastitim hashom. Unos `vracanje_u_prikaz` s istim hashom vraća prikaz; za svaki hash vrijedi posljednji unos. Promjena se vidi nakon novog builda i postavljanja stranice. Kopije u Git repozitoriju i na Arweaveu ostaju.

Format atestacija opisan je u `atestacije/README.md`, a format unosa u zapisnik intervencija u `INTERVENCIJE.md`. Na trajni zapis ne idu osobni podaci trećih osoba.

## Stil teksta

Tekst sučelja i dokumentacije piše se na hrvatskom, izravno i precizno, bez marketinških izraza.
