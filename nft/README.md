# Digitalni autorski primjerci eseja (ERC-721, skica za testnu mrežu)

Ova mapa sadrži ugovor, generator metapodataka, testove i deploy skripte za ograničenu seriju numeriranih autorskih primjeraka eseja „Slijepa proba: Turing, Wittgenstein i granica testa” (Nikola Čelan, ORCID [0009-0001-6517-5376](https://orcid.org/0009-0001-6517-5376)). Projekt je namijenjen isključivo lokalnom anvilu i testnoj mreži Base Sepolia. Ništa nije objavljeno ni izdano na pravoj mreži.

Arhivirani zapisi u korijenu repozitorija (`slijepa-proba.md`, `slijepa-proba.pdf`) ostaju netaknuti. Primjerak upućuje na njih preko Arweave zapisa i SHA-256 hasheva.

## Sastav

| Putanja | Sadržaj |
| --- | --- |
| `src/SlijepaProbaPrimjerci.sol` | ERC-721 + ERC-2981 + Ownable (OpenZeppelin 5.4.0) |
| `test/SlijepaProbaPrimjerci.t.sol` | Foundry testovi |
| `script/Deploy.s.sol` | deploy, dopušten samo na chain id 31337 (anvil) i 84532 (Base Sepolia) |
| `generator/generate.py` | Python (standardna biblioteka): provjera hasheva, JSON i SVG primjeraka |
| `generator/tests/` | unittest testovi generatora |
| `metadata/1.json`, `metadata/images/1.svg` | primjer metapodataka i slike primjerka 1 od 100 |
| `lib/` | git submoduli: `openzeppelin-contracts` (v5.4.0), `forge-std` (v1.10.0) |
| `.env.example` | predložak konfiguracije bez pravih vrijednosti |

## Ugovor

- Serija: `MAX_SUPPLY` je `immutable`, postavlja se pri deployu (zadano 100 u deploy skripti). Vrijednost 0 se odbija. Nijedna funkcija ne može povećati seriju.
- Izdavanje: `mint(address to)` smije pozvati samo vlasnik ugovora. Primjerci se numeriraju redom 1, 2, … `MAX_SUPPLY`; broj se ne može ponoviti ni preskočiti, a nakon posljednjeg primjerka `mint` javlja `SeriesFull`.
- Tantijemi (ERC-2981): primatelj i postotak zadaju se pri deployu; zadano 0 (isključeno). Gornja granica je 10 % (`MAX_ROYALTY_BPS = 1000`). Vlasnik ih može promijeniti ili isključiti funkcijom `setRoyalty(receiver, bps)`, gdje `bps = 0` isključuje tantijeme. ERC-2981 je signal tržnicama; plaćanje tantijema ovisi o tržnici.
- Ugovor nema payable funkcija, ne prodaje primjerke i nema funkcija za izmjenu već izdanih primjeraka.
- Podržana sučelja (ERC-165): ERC-165, ERC-721, ERC-721 Metadata, ERC-2981.

## Metapodaci: potpuno na lancu

Odabran je pristup (a): `tokenURI` vraća `data:application/json;base64,…`, a slika je SVG generiran u ugovoru (`svg(tokenId)`).

Razlozi:
1. Nema vanjske pohrane koju treba održavati ili plaćati; primjerak i njegov opis žive dokle god postoji lanac.
2. Sadržaj metapodataka određen je kodom ugovora i ne može se naknadno promijeniti, što odgovara načelu nepromjenjivosti arhiviranih zapisa u ovom repozitoriju.
3. Sam esej već je trajno pohranjen na Arweaveu; primjerak upućuje na njega i nosi njegove hasheve, pa nije potrebno novo slanje na Arweave ili IPFS.
4. Cijena: dulji bytecode poskupljuje deploy (jednokratno); čitanje `tokenURI` je besplatno.

Polja JSON-a: `name`, `description`, `image` (SVG u base64), `external_url` (https gateway), `title`, `author`, `orcid`, `arweave` (`ar://KwOW73YHzlECgXdWLeKBxoC72Sc5IyipAfj5IFGPa0U`), `arweave_gateway` (`https://arweave.net/KwOW73YHzlECgXdWLeKBxoC72Sc5IyipAfj5IFGPa0U`), `sha256_markdown`, `sha256_pdf`, `edition` („Primjerak 7 od 100”) i `attributes`.

Generator `generator/generate.py` proizvodi isti JSON i SVG izvan lanca, za pregled i provjeru. Prije zapisivanja računa SHA-256 datoteka `slijepa-proba.md` i `slijepa-proba.pdf` i prekida rad ako se ne podudaraju s vrijednostima upisanima u ugovor. Na lokalnom anvilu potvrđeno je da dekodirani `tokenURI(1)` odgovara izlazu generatora.

```
python nft/generator/generate.py --count 100 --max-supply 100 --out nft/metadata
```

## Ovisnosti i build

OpenZeppelin i forge-std su git submoduli (`.gitmodules` u korijenu repozitorija), zaključani na točne commitove:

```
git clone --recurse-submodules https://github.com/ncelan-star/otvoreni-zapis
# ili u postojećem klonu:
git submodule update --init --recursive
```

Foundry: https://book.getfoundry.sh/getting-started/installation (`curl -L https://foundry.paradigm.xyz | bash && foundryup`). Verzija kompajlera (0.8.28) zadana je u `foundry.toml`; forge je sam preuzima.

## Testovi

```
cd nft && forge build && forge test
python -m unittest discover -s nft/generator/tests -t nft/generator/tests -v   # iz korijena repozitorija
```

CI ih pokreće u zasebnom workflowu `.github/workflows/nft.yml`.

## Deploy na lokalni anvil

```
anvil                                   # u zasebnom terminalu
cd nft
forge script script/Deploy.s.sol --rpc-url http://127.0.0.1:8545 --broadcast --private-key <testni ključ koji ispiše anvil>
```

Ključevi koje ispisuje anvil javni su testni ključevi i vrijede samo lokalno.

## Deploy na Base Sepolia (testna mreža, chain id 84532)

1. Napravi zaseban testni novčanik (ne onaj s pravim sredstvima) i uvezi ga u Foundry keystore: `cast wallet import testnet --interactive`. Ključ se tako ne zapisuje u datoteke.
2. Nabavi testni ETH na Base Sepoliji iz besplatnog fauceta (popis: https://docs.base.org/base-chain/tools/network-faucets). Testni ETH nema tržišnu vrijednost.
3. `cp .env.example .env` i upiši `NFT_OWNER`, `NFT_MAX_SUPPLY`, po želji `NFT_ROYALTY_RECEIVER` i `NFT_ROYALTY_BPS`. `.env` je u `nft/.gitignore`.
4. Deploy:
   ```
   source .env
   forge script script/Deploy.s.sol --rpc-url "$BASE_SEPOLIA_RPC_URL" --account testnet --sender <adresa> --broadcast
   ```
   Skripta odbija rad na svakoj mreži osim 31337 i 84532.
5. Izdavanje primjerka: `cast send <ugovor> "mint(address)" <primatelj> --account testnet --rpc-url "$BASE_SEPOLIA_RPC_URL"`.
6. Verifikacija izvornog koda (po želji): dodati `--verify --etherscan-api-key <ključ iz Basescana>` u korak 4 ili naknadno `forge verify-contract`. API ključ drži se u okruženju, nikad u repozitoriju.

## Kasnije izdavanje na pravoj mreži (samo opis, ništa nije napravljeno)

1. Odluke: mreža (npr. Base, Ethereum), konačan broj primjeraka, tantijemi, adresa vlasnika (preporuka: hardverski novčanik ili multisig).
2. Pravna i porezna provjera prije bilo kakve prodaje (vidi niže).
3. Deploy skripta trenutačno odbija prave mreže. Za pravu mrežu dodaje se izričito odobreni chain id u zasebnom, pregledanom PR-u.
4. Deploy, verifikacija koda na block exploreru, provjera `tokenURI` i `royaltyInfo` na prvom primjerku.
5. Okvirni troškovi [TREBA PROVJERITI]: na Base mreži deploy i izdavanje 100 primjeraka obično staju od nekoliko centi do nekoliko eura ukupno; na Ethereumu deploy ovog ugovora (~3 milijuna gasa, ovisno o optimizaciji) može stajati od desetak do stotinjak eura i više, ovisno o cijeni gasa i ETH-a u trenutku izdavanja. Točan iznos procjenjuje se `forge script` simulacijom bez `--broadcast` neposredno prije izdavanja.

## Prodaja, porezi i regulativa

Ugovor ne prodaje primjerke. Ako se primjerci budu prodavali, to se radi izvan ugovora (npr. izravno ili preko tržnice).

Prodaja primjeraka u EU može imati porezne posljedice (PDV, porez na dohodak) i, ovisno o načinu prodaje, otvoriti pitanja iz Uredbe (EU) 2023/1114 o tržištima kriptoimovine (MiCA). Prije prodaje potrebna je pravna i porezna provjera. Konkretno [TREBA PROVJERITI]:

- porezni tretman prodaje digitalnog primjerka autorskog djela u Hrvatskoj (PDV, stopa, mjesto oporezivanja za kupce iz drugih država);
- tretman primitaka u kriptoimovini kao dohotka od samostalne djelatnosti ili drugog dohotka;
- primjenjuje li se MiCA na ovu seriju (iznimka za jedinstvenu i nezamjenjivu kriptoimovinu i pitanje serije istovrsnih primjeraka);
- autorskopravni opseg: primjerak ne prenosi autorska prava na esej, što treba jasno navesti pri prodaji.
