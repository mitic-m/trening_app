// Dugmad za vežbe. Koriste ih stranice Planovi i Unos treninga.

// Dugme koje može da bude označeno (plavo)
function klik(tekst, izabrano, akcija) {
  const d = document.createElement("button");
  d.className = izabrano ? "klik izabrano" : "klik";
  d.textContent = tekst;
  d.setAttribute("aria-pressed", izabrano);
  d.onclick = akcija;
  return d;
}
