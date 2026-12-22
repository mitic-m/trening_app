from pwdlib import PasswordHash

# Preporučeni algoritam (Argon2): spor namerno, da je pogađanje lozinki skupo
_hes = PasswordHash.recommended()


def napravi_hes(lozinka: str) -> str:
    """Od lozinke pravi heš koji se čuva u bazi. Iz heša se lozinka ne može vratiti."""
    return _hes.hash(lozinka)


def proveri_lozinku(lozinka: str, hes: str) -> bool:
    """Proverava da li ukucana lozinka odgovara hešu iz baze."""
    return _hes.verify(lozinka, hes)
