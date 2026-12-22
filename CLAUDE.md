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

## Sledeći korak
1. Šta se radi danas: izabereš klijenta i vidiš koji dan plana mu je na redu (posle poslednjeg odrađenog treninga).
2. Klijenti sami upisuju šta su uradili na treningu. Ovo zahteva prijavu (login), da svaki klijent vidi i menja samo svoje podatke.

## Ideje za kasnije (ne raditi sada)
- Slike mašina u teretani i njihova lokacija (teretana ima više spratova).
- Alternativne vežbe/mašine ("ako je ova zauzeta, koristi onu").
