# Napomene uz nacrt engleskog prijevoda

Status: nacrt, neobjavljeno i nearhivirano.

## Podaci o prijevodu

- Nacrt: `nacrti/en/blind-trial.md`
- Izvornik: `slijepa-proba.md`, Nikola Čelan (ORCID 0009-0001-6517-5376)
- Arweave TX ID izvornika: `KwOW73YHzlECgXdWLeKBxoC72Sc5IyipAfj5IFGPa0U`
- Prijevod: Claude Opus 5.6 (Perplexity Computer), 1. siječnja 2027.; autorove odluke i ispravci uneseni istog dana

Prethodni SHA-256: 0712aaaaada2fc273090528b8ab9c749737d51129dfe61ceabe03f232ff9bc68

## Autorove odluke (1. siječnja 2027.)

1. **Naslov:** „The Blind Test: Turing, Wittgenstein and the Limit of the Test”. Naziv datoteke ostaje `blind-trial.md`. U cijelom tekstu stoji „blind test”.
2. **Pojmovi:** stavka = stake; uzmak = withdrawal; digitalni larpurlartizam = digital *l'art pour l'art*. Posljednja dva ne pojavljuju se u eseju i navedena su samo u glosaru.
3. **Napomena o prijevodu:** „Translated from the Croatian by the author with the assistance of Claude Opus 5.6; reviewed by the author.” Stoji iza izvora. Navod o autorovu pregledu mora biti točan u trenutku objave.
4. **Autorsko pravo:** tvrdnja je sužena na praksu u SAD-u, uz U.S. Copyright Office (siječanj 2025.) i *Thaler v. Perlmutter* (18. ožujka 2025.).
5. **Namjerno zadržano:** „whether a stake has remained in the game” i „A Rule Does Not Carry Itself”.

## Glosar

| Hrvatski | Engleski | Napomena |
| --- | --- | --- |
| slijepa proba | blind test | Gubi se „proba” kao glazbena i kazališna proba. |
| stavka | stake | „Stake” je i uobičajen prijevod za „ulog”. `PRAVILNIK.md` rabi obje riječi; u njegovu prijevodu treba ih razlikovati. |
| crna kutija | black box | Ustaljen termin. |
| sandbox na izlazu / na volumenu | sandbox at the output / on volume | Engleski čitatelj očekuje izolirano izvođenje koda. |
| uzmak | withdrawal | Objašnjenje u glosaru autorovo je. |
| digitalni larpurlartizam | digital *l'art pour l'art* | Autorovo objašnjenje: „the refusal to use beauty as a means to an end, even when it can be produced freely”. |

Ostali stalni izbori: raspodjela sudova = distribution of judgements; postavka = set-up; funkcija prijenosa = transfer function; uhvatiti za potez = hold to a move; granica = limit.

## Odstupanja od izvornika

1. **Predavanja iz 1939., str. 217.** Redoslijed je usklađen s izvorom: Wittgensteinovo pitanje, zatim Turingova rečenica. Dodana je poveznica „The reply leaves Wittgenstein's question standing”.
2. **Watermark.** „Od studenoga 2026.” zamijenjeno je rasponom od listopada do studenoga 2026. Dodano je da oznaka vrijedi za tekst nastao nakon uključivanja. Rečenica je podijeljena na tri.
3. **Crna kutija.** Dodani su navodi Ashbyja i Wienera. „In the terms of this essay” označava „transfer function” kao autorov izraz.
4. **Autorsko pravo.** Vidi odluku 4.
5. **§43 i §201.** Autorove hrvatske parafraze zamijenjene su Anscombeinim tekstom.
6. **„He does not know his name.”** „Their” je usklađeno s „him” u prethodnoj rečenici.
7. **Turing i solipsizam.** Autor je proširio odlomak: dodani su tijek prigovora, „polite convention” i stranica navoda (str. 447).
8. **Tractatus.** Završna rečenica odlomka slijedi Ogdenov prijevod.

Hrvatski arhivirani izvornik zadržava raniji redoslijed navoda sa str. 217, raniji datum watermarka i širu tvrdnju o autorskom pravu. Ispravci za hrvatsku verziju mogu ući u planiranu v0.2.

## Provjera izvora

Uspoređeno s tekstom izvora: Turing 1950.; *Philosophical Investigations* §§43, 67, 201, 202 (digitalni prijepis izdanja Macmillan 1958.; autor navodi izdanje Blackwell 1967., otisak 1986.); predavanja 1939., str. 217 (sken izdanja Harvester 1976.); *Tractatus*, Ogden; dartmouthski prijedlog; ALPAC; Lighthill; Ashby, pogl. 6, str. 86; Wiener 1961., str. x–xi, bilj. 1; U.S. Copyright Office, 2. dio; *Thaler v. Perlmutter*; amandman I-1358 i glasanje br. 9759.

Watermark: Anthropicova stranica potvrđuje oznake na starijim modelima i navodi da tekst nastao prije podrške ne mora nositi oznaku. Arhivirana Anthropicova stranica za pomoć pokazuje oznake teksta na modelima Fable 5, Opus 4.8 i Sonnet 5 u snimci od 1. listopada 2026.; Anthropicove bilješke o izdanjima bilježe sljedeće modele 3. i 16. studenoga 2026.

**Odlučeno (1. siječnja 2027.):** autor zadržava formulaciju „between October and November 2026”. Razmotreno: ista snimka prikazuje i stariji model Opus 5 kao označen, i to bez napomene o uvođenju u tijeku. Uvođenje je zato vjerojatno počelo prije listopada. Prijedlog je bio „by November 2026”.

### Provjereno u izdanjima (prema autorovoj provjeri)

- [x] *Philosophical Investigations*, §§43, 67, 201, 202 (Anscombe, Blackwell 1967, otisak 1986.): str. 20e, 32e, 81e.
- [x] *Remarks on the Philosophy of Psychology* I, §1096: potvrđeno kod Floyd, Copelanda i Rapaporta (str. 191e); u eseju ispravljeno u ‘Machines’.

## Prije objave

- Redak `Previous SHA-256` nalazi se na kraju eseja, iza napomene o prijevodu. Provjera nepromjenjivosti prepoznaje ga.
- Oznake `Language` i `Previous-TX-ID` opisane su u `CONTRIBUTING.md`. Arhivirani `ARWEAVE.md` ostaje nepromijenjen.
- Engleski naziv serije u oznaci `Series` traži odgovarajući unos u `site/src/zapisi.json` kad se zapis doda u katalog.
- Oznaka `Source` upućuje na hrvatski izvornik na Substacku.
- Svaka izmjena eseja mijenja njegov SHA-256, pa pripremu tada treba ponoviti.
- Mapa `priprema/` je u `.gitignore` i ovdje je izričito dodana u Git.
