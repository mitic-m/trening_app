import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
from pwdlib import PasswordHash

# ---------- Lozinke ----------

# Preporučeni algoritam (Argon2): spor namerno, da je pogađanje lozinki skupo
_hes = PasswordHash.recommended()


def napravi_hes(lozinka: str) -> str:
    """Od lozinke pravi heš koji se čuva u bazi. Iz heša se lozinka ne može vratiti."""
    return _hes.hash(lozinka)


def proveri_lozinku(lozinka: str, hes: str) -> bool:
    """Proverava da li ukucana lozinka odgovara hešu iz baze."""
    return _hes.verify(lozinka, hes)


# ---------- Tokeni (propusnice posle prijave) ----------

ALGORITAM = "HS256"
TRAJANJE_TOKENA = timedelta(hours=24)  # posle toga mora ponovo da se prijavi

# Tajni ključ kojim server "potpisuje" tokene. Ko ima ključ, može da pravi
# lažne tokene, zato je u posebnom fajlu koji ne ide na git (.gitignore).
# Pravi se sam pri prvom pokretanju.
_KLJUC_FAJL = Path(__file__).parent / ".tajni_kljuc"
if not _KLJUC_FAJL.exists():
    _KLJUC_FAJL.write_text(secrets.token_urlsafe(32))
TAJNI_KLJUC = _KLJUC_FAJL.read_text().strip()


def otisak_lozinke(lozinka_hes: str) -> str:
    """Kratka oznaka lozinke koja ide u token. Kad se lozinka promeni, menja se i
    oznaka, pa tokeni napravljeni sa starom lozinkom odmah prestaju da važe."""
    return hmac.new(TAJNI_KLJUC.encode(), lozinka_hes.encode(), hashlib.sha256).hexdigest()[:16]


def napravi_token(korisnik_id: int, korisnicko_ime: str, lozinka_hes: str) -> str:
    """Pravi potpisan token koji kaže ko je korisnik i do kada token važi."""
    podaci = {
        "sub": str(korisnik_id),  # "subject": na koga se token odnosi
        "ime": korisnicko_ime,
        "loz": otisak_lozinke(lozinka_hes),
        "exp": datetime.now(timezone.utc) + TRAJANJE_TOKENA,  # rok važenja
    }
    return jwt.encode(podaci, TAJNI_KLJUC, algorithm=ALGORITAM)


def procitaj_token(token: str) -> tuple[int, str, str] | None:
    """Vraća (id, korisničko ime, otisak lozinke) iz tokena, ili None ako je token lažan ili istekao."""
    try:
        podaci = jwt.decode(token, TAJNI_KLJUC, algorithms=[ALGORITAM])
        return int(podaci["sub"]), podaci["ime"], podaci["loz"]
    except (jwt.InvalidTokenError, KeyError, ValueError):
        return None
