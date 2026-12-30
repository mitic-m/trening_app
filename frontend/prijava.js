// Zajednički kod za sve stranice koje traže prijavu.

// Token se čuva u browseru, da ne mora da se prijavljuje na svakoj stranici
if (!localStorage.getItem("token")) {
  location.href = "/app/prijava.html";
}

// Radi isto što i fetch, samo uz svaki zahtev pošalje i token
async function api(url, opcije = {}) {
  const zaglavlja = {
    ...opcije.headers,
    Authorization: "Bearer " + localStorage.getItem("token"),
  };
  const odgovor = await fetch(url, { ...opcije, headers: zaglavlja });
  if (odgovor.status === 401) {
    odjava();                    // token je istekao ili ne važi
    return new Promise(() => {}); // stranica se menja, ne nastavljaj dalje
  }
  return odgovor;
}

function odjava() {
  localStorage.removeItem("token");
  location.href = "/app/prijava.html";
}

// Običan link ne šalje token, pa PDF prvo preuzmemo, a onda ga otvorimo
async function otvoriPdf(planId) {
  // Prozor se otvara odmah na klik, inače ga browser blokira kao reklamu
  const prozor = window.open("", "_blank");
  const odgovor = await api(`/planovi/${planId}/pdf`);
  if (!odgovor.ok) {
    if (prozor) prozor.close();
    alert("PDF nije mogao da se napravi.");
    return;
  }
  const adresa = URL.createObjectURL(await odgovor.blob());
  if (prozor) prozor.location = adresa;
  else location.href = adresa;
}

// Ko je prijavljen (uloga i klijent_id). Server se pita samo jednom po stranici.
const prijavljen = localStorage.getItem("token")
  ? api("/ja").then((odgovor) => odgovor.json())
  : new Promise(() => {});

// Delovi stranice označeni sa data-uloga="trener" ili "klijent" su na početku
// sakriveni (hidden), a ovde se prikažu samo onoj ulozi kojoj su namenjeni.
// To je samo zbog preglednosti: podatke štiti server, ne sakrivanje dugmadi.
prijavljen.then((korisnik) => {
  for (const deo of document.querySelectorAll("[data-uloga]")) {
    deo.hidden = deo.dataset.uloga !== korisnik.uloga;
  }
});

// Za trenerske stranice: klijenta vraća na početnu
async function samoZaTrenera() {
  const korisnik = await prijavljen;
  if (korisnik.uloga !== "trener") {
    location.href = "/app/";
    return new Promise(() => {});
  }
}

// Ako u adresi piše npr. ?klijent=2, u listi sa id-jem "klijent" izabere stavku 2.
// Tako stranica klijenta otvara unos ili plan sa već izabranim klijentom.
function izaberiIzAdrese(idSelekta) {
  const vrednost = new URLSearchParams(location.search).get(idSelekta);
  const lista = document.getElementById(idSelekta);
  if ([...lista.options].some((o) => o.value === vrednost)) lista.value = vrednost;
}

// Broj ponavljanja za prikaz: "8", a kod vežbi na sekunde (npr. plank) "30 s"
function kolicina(broj, vezba) {
  return vezba.jedinica === "sekunde" ? `${broj} s` : `${broj}`;
}

// Kilaža za prikaz: "100 kg", a kod zgiba i sličnih "+10 kg" (dodatni teg)
function kilazaTekst(kilaza, vezba) {
  return `${vezba.sopstvena_tezina ? "+" : ""}${kilaza} kg`;
}

// Više istih serija za prikaz: "3 x 5, 100 kg", "2 x 10, +10 kg" ili samo "2 x 10"
function serijeTekst(stavka) {
  const tekst = `${stavka.serije} x ${kolicina(stavka.ponavljanja, stavka.vezba)}`;
  return stavka.kilaza ? `${tekst}, ${kilazaTekst(stavka.kilaza, stavka.vezba)}` : tekst;
}

// Jedna urađena serija za prikaz: "60 kg x 8", "+10 kg x 8", "bodyweight x 8" ili "30 s"
function serijaTekst(serija, vezba) {
  const broj = kolicina(serija.ponavljanja, vezba);
  if (vezba.sopstvena_tezina && !serija.kilaza) {
    return vezba.jedinica === "sekunde" ? broj : `bodyweight x ${broj}`;
  }
  return `${kilazaTekst(serija.kilaza, vezba)} x ${broj}`;
}

// Upisan tekst pretvara u kilažu. Prihvata i zarez: "62,5" je 62.5.
// Prazno vraća null, a ako nije ispravna kilaža, vraća NaN.
function procitajKilazu(tekst) {
  const cisto = tekst.trim().replace(",", ".");
  if (cisto === "") return null;
  const broj = Number(cisto);
  return Number.isFinite(broj) && broj >= 0 ? broj : NaN;
}
