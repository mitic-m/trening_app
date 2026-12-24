# Trening aplikacija

## O meni
- Ja sam trener i tek učim programiranje. Komuniciraj na srpskom.
- Želim kompletan kod, ali svaki deo objasni. Radimo korak po korak.

## Projekat
- Backend: FastAPI + SQLite.
- Aplikacija služi meni (treneru) i mojim klijentima. Planove i klijente unosim ja, a treninge mogu da upisuju i klijenti sami.
- Kasnije možda: klijenti vide svoje podatke na telefonu.

## Šta aplikacija vodi
- Klijent: ime, prezime, datum rođenja (za sada samo to). Godine se računaju iz datuma rođenja, ne čuvaju se posebno.
- Plan treninga: svaki klijent ima svoj plan. Ne delimo jedan plan na više klijenata, ali hoću opciju da kopiram postojeći plan novom klijentu pa ga izmenim.
- Klijente treniram full body 3x nedeljno, pa dane ne imenujemo po mišićnim grupama (npr. "noge"), nego po glavnoj vežbi tog dana.
- Evidencija treninga: šta je urađeno tog dana, koje vežbe, težine, broj serija, subjektivni osećaj (kako se osećao tokom treninga i u kakvom stanju je došao).

## Urađeno
- Klijenti, katalog vežbi, planovi (dani, vežbe, serije i ponavljanja), kopiranje plana drugom klijentu.
- Unos treninga (workout logging): kilaža i ponavljanja po seriji, osećaj, komentar (`/treninzi`, `/serije`, `frontend/unos.html`).
- Istorija klijenta po vežbi i PDF plana.
- Šta se radi danas: na unosu treninga sam se bira dan koji je klijentu na redu (`/planovi/{plan_id}/danas`).
- Pregled klijenta (`frontend/klijent.html?id=...`): godine, nalog, planovi sa danom na redu i poslednji treninzi. Unos, plan i istorija primaju `?klijent=` (i `?plan=`) da klijent bude već izabran.
- Prijava i nalozi: trener sme sve, klijent sam upisuje treninge i vidi samo svoje podatke.
  - `bezbednost.py`: heš lozinke (pwdlib, Argon2) i JWT token (važi 24h). Tajni ključ je u `.tajni_kljuc` (pravi se sam, ne ide na git).
  - Klijente dodaje i briše trener na `frontend/klijenti.html`, gde im pravi i naloge (`POST /korisnici`). Bez prijave može samo prvi nalog trenera, dok nijedan ne postoji.

## Pravila za kod
- Svaki novi endpoint mora da ima zaštitu: `samo_trener`, ili `trenutni_korisnik` uz `proveri_pristup` / `nadji_plan` / `nadji_dan` / `nadji_trening` / `nadji_seriju`.
- Frontend šalje zahteve preko `api()` iz `frontend/prijava.js` (dodaje token), ne direktno preko `fetch`.
- Delovi stranice samo za jednu ulogu: `data-uloga="trener"` ili `data-uloga="klijent"`, uz `hidden`. Stranice samo za trenera pozivaju `samoZaTrenera()`.

## Sledeći korak
- Još nije određen.

## Ideje za kasnije (ne raditi sada)
- Slike mašina u teretani i njihova lokacija (teretana ima više spratova).
- Alternativne vežbe/mašine ("ako je ova zauzeta, koristi onu").
