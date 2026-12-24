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
