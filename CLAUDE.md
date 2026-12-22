# Trening aplikacija

## O meni
- Ja sam trener i tek učim programiranje. Komuniciraj na srpskom.
- Želim kompletan kod, ali svaki deo objasni. Radimo korak po korak.

## Projekat
- Backend: FastAPI + SQLite.
- Aplikacija služi meni (treneru) i mojim klijentima. U prvoj verziji samo ja unosim podatke.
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

## Sledeći korak
Klijenti sami upisuju šta su uradili na treningu. Ovo zahteva prijavu (login), da svaki klijent vidi i menja samo svoje podatke. Redosled:
1. ~~Tabela korisnika (`Korisnik`: korisničko ime, heš lozinke, uloga trener/klijent, veza sa klijentom).~~ Urađeno.
2. ~~Bezbedno čuvanje lozinke (heš).~~ Urađeno: `bezbednost.py` (pwdlib, Argon2), pravljenje naloga preko `POST /korisnici`. Za sada nije zaštićeno, to dolazi u koraku 4.
3. ~~Prijava (token).~~ Urađeno: `POST /prijava` vraća JWT token (važi 24h), `GET /ja` kaže ko je prijavljen. Zavisnost `trenutni_korisnik` u `main.py` se koristi za zaštitu u koraku 4. Tajni ključ za potpis tokena je u `.tajni_kljuc` (pravi se sam, ne ide na git).
4. Zaštita endpointa: trener sme sve, klijent samo svoje.
5. Frontend: stranica za prijavu i unos treninga za klijenta.

## Ideje za kasnije (ne raditi sada)
- Slike mašina u teretani i njihova lokacija (teretana ima više spratova).
- Alternativne vežbe/mašine ("ako je ova zauzeta, koristi onu").
