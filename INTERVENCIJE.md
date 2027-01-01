# Javni zapisnik intervencija

Evidencija izmjena pravila i zakonskih uklanjanja iz lokalnog prikaza, prema `PRAVILNIK.md` (pravilo 3). Zapisnik se samo dopunjava: postojeći unosi se ne mijenjaju i ne brišu. Uklanjanje iz lokalnog prikaza ne briše trajni zapis na Arweaveu ni njegov hash.

Stanje: nema upisanih intervencija.

## Format unosa

Svaki unos je zaseban blok ` ```json ` u odjeljku „Evidencija”, redom od najstarijeg. Polja:

| Polje | Obavezno | Opis |
| --- | --- | --- |
| `id` | da | redni broj unosa, počinje od 1 |
| `datum` | da | datum intervencije, `GGGG-MM-DD` |
| `vrsta` | da | `zakonsko_uklanjanje_iz_prikaza`, `vracanje_u_prikaz`, `izmjena_pravila` ili `ispravak_prikaza` |
| `pravna_osnova` | da | propis i odredba, npr. `Uredba (EU) 2022/2065, čl. 16` ili `17 U.S.C. § 512(c)`; za izmjenu pravila `PRAVILNIK.md, pravilo 1` |
| `propis` | za uklanjanje | `DSA`, `DMCA` ili `GDPR` |
| `autor_ili_operater` | da | ime osobe ili operatera sučelja koji je intervenciju proveo |
| `zapis_sha256` | da | SHA-256 zapisa na koji se intervencija odnosi |
| `prethodni_sha256` | da | SHA-256 prethodne verzije zapisa ili `null` ako je nema |
| `opseg` | za uklanjanje | `lokalni_prikaz` |
| `opis` | da | kratak opis bez osobnih podataka trećih osoba |
| `zahtjev_ref` | ne | oznaka zahtjeva ili odluke bez osobnih podataka |

JSON shema: `scripts/verify/schemas/intervencija.schema.json`. Provjera: `python scripts/verify --offline`.

Primjer (nije upisan u evidenciju):

```text
{
  "id": 1,
  "datum": "2027-01-15",
  "vrsta": "zakonsko_uklanjanje_iz_prikaza",
  "pravna_osnova": "Uredba (EU) 2022/2065, čl. 16",
  "propis": "DSA",
  "autor_ili_operater": "Nikola Čelan",
  "zapis_sha256": "<64 heksadecimalna znaka>",
  "prethodni_sha256": null,
  "opseg": "lokalni_prikaz",
  "opis": "Tekst uklonjen iz prikaza na zapis.nikolacelan.hr nakon obavijesti o nezakonitom sadržaju."
}
```

## Evidencija

Nema unosa.
