# Otvoreni zapis bez uredničkog praga — pravilnik v0.1

Autor i prvi korisnik: Nikola Čelan (ORCID 0009-0001-6517-5376)
Datum: 27. prosinca 2026.

## Svrha
Sustav razdvaja pravo na javnu objavu od postupka vrednovanja. Autor objavljuje tekst bez prethodnog uredničkog odobrenja i bez skrivenog odbijanja. Vidljivost, kritika i težina teksta nastaju nakon objave kroz javne, kriptografski potpisane recenzije i otvoreno indeksiranje.

## Pravila
1. Pravila su javna, kratka i verzionirana u otvorenom Git repozitoriju s kriptografskim sažetkom svake verzije.
2. Tehnički standard javnog zapisa otvoren je svima bez prethodne dozvole. Politika prikaza na konkretnom web sučelju usklađena je s EU DSA-om, DMCA-om i GDPR-om.
3. Svaka izmjena pravila i svako zakonsko uklanjanje iz lokalnog prikaza bilježi se u javnom dnevniku intervencija s datumom, pravnom osnovom i hashom zapisa.

## Zapis
Svaki tekst objavljuje se kao nepromjenjivi javni zapis (Markdown + PDF + SHA-256) na trajnoj mreži (Arweave) i povezuje s trajnim identitetom autora (ORCID i javni kriptografski ključ). Ispravci i prijevodi objavljuju se kao nove verzije s referencom na prethodni hash, bez brisanja povijesti. Na trajni zapis spremaju se isključivo autorski radovi i javne recenzije, bez osobnih podataka trećih osoba.

## Tržište (recenzija s ulogom)
Recenzije, prigovori i potvrde ulaze kao kriptografski potpisane atestacije (EAS ili Nostr NIP-32) vezane za točan hash teksta. U prvoj fazi ulog je potpisna i reputacijska stavka: recenzent — ili imenovani operator AI revizije s navedenim modelom i datumom — stavlja ime, ORCID ili javni ključ iza tvrdnje koja ostaje trajno provjerljiva. U drugoj fazi uvodi se mali povratni anti-spam depozit u stabilnoj valuti, bez vlastitog špekulativnog tokena i bez orakuluma koji novčano presuđuje filozofsku istinu. Čitatelj sam bira filtar vidljivosti.

## Legitimacija
Sustav ne izdaje središnji pečat istine i ne skriva odluku iza anonimnog algoritma. Legitimacija nastaje postupno i naknadno: iz postojanosti argumenta pred javnim osporavanjima i vidljivog traga tko je tekst podržao ili osporio. Nijedna recenzija ni intervencija operatora sučelja ne može nestati bez traga.

## Granice
Sustav ne lansira vlastitu kriptovalutu, ne delegira normativnu presudu glasanju tokenima i ne tvrdi da kod poništava zakon. Stroj provodi integritet zapisa, vremenski žig i vidljivost traga; odgovornost za argument i zakonsku usklađenost sučelja ostaje na imenovanim ljudima.

## Prvi zapis
„Slijepa proba: Turing, Wittgenstein i granica testa”, prvi tekst serije „Filozofija umjetne inteligencije”, objavljen na Substacku 27. prosinca 2026.
- Izvornik: https://nikolacelan.substack.com/p/slijepa-proba-turing-wittgenstein
- SHA-256 (slijepa-proba.md): 0712aaaaada2fc273090528b8ab9c749737d51129dfe61ceabe03f232ff9bc68
- SHA-256 (specifikacija-v01.md): c4a7fbce7b1eac2435d833d43d0f4d888f68dac8a73f81cf428a30355354ff27
