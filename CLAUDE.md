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
- Klijenti, katalog vežbi, planovi (dani i vežbe), kopiranje plana drugom klijentu.
- Plan je samo spisak vežbi po danima, bez serija, ponavljanja i kilaže. Na stranici Planovi klik dodaje vežbu u dan, a drugi klik je uklanja.
- Unos treninga (workout logging, `frontend/unos.html`): na vrhu prošli trening i dan koji je na redu, ispod vežbe tog dana, svaka sa poljima za serije, ponavljanja i kilažu (bez podrazumevanih vrednosti). Ostale vežbe se dodaju na „+ Dodaj drugu vežbu“. Uz to osećaj i komentar (`/treninzi`, `/serije`).
- Ispravka i brisanje upisanog treninga: `unos.html?trening=...` (`PUT` i `DELETE /treninzi/{id}`), i za trenera i za klijenta (samo svoje). `PUT` zamenjuje ceo trening, sa svim serijama.
- Izmena i brisanje vežbi iz kataloga, na dnu stranice Planovi (`PUT` i `DELETE /vezbe/{id}`). Vežba koja je u planu ili u treninzima ne može da se obriše.
- Istorija klijenta po vežbi i PDF plana.
- Šta je na redu (`/planovi/{plan_id}/danas`): dani se rotiraju, na redu je dan posle poslednjeg odrađenog. Propušten trening ne propada, nego se radi sledeći put. Dan može i ručno da se promeni.
- Pregled klijenta (`frontend/klijent.html?id=...`): godine, nalog, planovi sa danom na redu i poslednji treninzi. Unos, plan i istorija primaju `?klijent=` (i `?plan=`) da klijent bude već izabran.
- Prijava i nalozi: trener sme sve, klijent sam upisuje treninge i vidi samo svoje podatke.
  - `bezbednost.py`: heš lozinke (pwdlib, Argon2) i JWT token (važi 24h). Tajni ključ je u `.tajni_kljuc` (pravi se sam, ne ide na git).
  - Svako menja svoju lozinku na `frontend/lozinka.html` (`PUT /ja/lozinka`, traži sadašnju), a trener klijentu postavlja novu na stranici Klijenti (`PUT /korisnici/{id}/lozinka`). Token sadrži otisak lozinke, pa posle promene stari tokeni ne važe.
  - Klijente dodaje i briše trener na `frontend/klijenti.html`, gde im pravi i naloge (`POST /korisnici`). Bez prijave može samo prvi nalog trenera, dok nijedan ne postoji.

## Pravila za kod
- Svaki novi endpoint mora da ima zaštitu: `samo_trener`, ili `trenutni_korisnik` uz `proveri_pristup` / `nadji_plan` / `nadji_dan` / `nadji_trening` / `nadji_seriju`.
- Frontend šalje zahteve preko `api()` iz `frontend/prijava.js` (dodaje token), ne direktno preko `fetch`.
- Delovi stranice samo za jednu ulogu: `data-uloga="trener"` ili `data-uloga="klijent"`, uz `hidden`. Stranice samo za trenera pozivaju `samoZaTrenera()`.
- Grupe vežbi, njihov redosled i početni katalog su u `katalog.py`. Dan plana uvek prikazuje vežbe tim redom (`DanPlana.vezbe`).
- Dugmad za vežbe (`klik()`) su u `frontend/vezbe.js` i `vezbe.css`, zajednička za Planove i Unos treninga.
- Vežba ima `jedinica`: `ponavljanja` ili `sekunde` (plank). Kod sekundi polje `ponavljanja` znači broj sekundi. Za prikaz koristi `kolicina()`, `serijeTekst()` i `serijaTekst()` iz `prijava.js`.
- Vežba ima `sopstvena_tezina` (zgib, propadanja, sklekovi, plank): kilaža je dodatni teg (+10 kg), a bez nje je bodyweight. Bodyweight serija ima `kilaza = 0`.
- Kolone `serije`, `ponavljanja` i `kilaza` u tabeli `vezbe_u_danu` se više ne koriste.
- `create_all` ne dodaje kolone u postojeće tabele. Nova kolona se dodaje kao u `pripremi_katalog()`, uz prethodnu rezervnu kopiju baze.

## Sledeći korak
- Još nije određen.

## Ideje za kasnije (ne raditi sada)
- Slike mašina u teretani i njihova lokacija (teretana ima više spratova).
- Alternativne vežbe/mašine ("ako je ova zauzeta, koristi onu").
