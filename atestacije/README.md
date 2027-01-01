# Atestacije

Mapa za buduće atestacije recenzija, prigovora i potvrda vezane za SHA-256 arhiviranog zapisa. Trenutačno nema atestacija.

Svaka atestacija je zasebna datoteka `.json` u jednom od dva formata:

- `eas` — Ethereum Attestation Service; shema: `scripts/verify/schemas/eas-attestation.schema.json`
- `nostr-nip32` — Nostr događaj kind 1985 s oznakama `["L", "org.otvorenizapis"]`, `["l", <vrsta>, "org.otvorenizapis"]` i `["x", <sha256 zapisa>]`; shema: `scripts/verify/schemas/nostr-nip32-label.schema.json`

Polje `zapis_sha256` mora biti hash iz tablice u `ARWEAVE.md`. Polje `vrsta` ima vrijednost `recenzija`, `prigovor` ili `potvrda`.

`python scripts/verify` provjerava strukturu prema shemi i vezu s hashom zapisa. Kriptografski potpis (EAS EIP-712 ili Nostr Schnorr) ova verzija alata ne provjerava i to navodi u rezultatu kao NEPROVJERENO.

Predložak naziva datoteke: `GGGG-MM-DD-<vrsta>-<potpisnik>.json`.
