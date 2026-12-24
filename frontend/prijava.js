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
