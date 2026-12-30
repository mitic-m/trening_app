"""Grupe vežbi, njihov redosled i početni katalog."""

from sqlalchemy import inspect, text

# Redosled u ovoj listi je redosled svuda: u katalogu, planu, unosu i PDF-u
GRUPE = [
    "Donji deo, push",
    "Donji deo, pull",
    "Gornji deo, push",
    "Gornji deo, pull",
    "Dodatak",
]

POCETNE_VEZBE = {
    "Donji deo, push": [
        "Čučanj", "Prednji čučanj", "Leg press", "Bugarski čučanj", "Iskorak", "Goblet čučanj",
    ],
    "Donji deo, pull": [
        "Mrtvo dizanje", "Rumunsko mrtvo dizanje", "Hip thrust", "Leg curl",
    ],
    "Gornji deo, push": [
        "Benč", "Kosi potisak", "Potisak bučicama na ravnoj klupi",
        "Stojeći potisak", "Propadanja", "Sklekovi",
    ],
    "Gornji deo, pull": [
        "Zgib", "Lat mašina", "Veslanje šipkom u pretklonu",
        "Veslanje bučicom", "Veslanje na sajli",
    ],
    "Dodatak": [
        "Biceps pregib", "Triceps na sajli", "Lateralno podizanje", "Face pull", "Plank",
    ],
}

# Vežbe koje se mere u sekundama, a ne u ponavljanjima
NA_SEKUNDE = {"Plank"}

# Vežbe sa sopstvenom težinom (bodyweight): kilaža je dodatni teg i može da izostane
SOPSTVENA_TEZINA = {"Zgib", "Propadanja", "Sklekovi", "Plank"}


def redosled(vezba) -> tuple[int, int]:
    """Ključ za sortiranje: prvo po grupi, a unutar grupe po redu dodavanja."""
    grupa = GRUPE.index(vezba.kategorija) if vezba.kategorija in GRUPE else len(GRUPE)
    return grupa, vezba.id


def dodaj_kolonu(veza, tabela: str, kolona: str, opis: str) -> bool:
    """Dodaje kolonu ako je nema. Vraća True ako je dodata, a False ako je već tu."""
    if kolona in {k["name"] for k in inspect(veza).get_columns(tabela)}:
        return False
    veza.execute(text(f"ALTER TABLE {tabela} ADD COLUMN {kolona} {opis}"))
    return True


def pripremi_katalog(engine):
    """Dopunjava staru bazu novim kolonama i jednom upisuje početne vežbe.

    create_all pravi samo tabele koje ne postoje, a postojećim ne dodaje kolone,
    pa to ovde radimo sami. Kad je jednom urađeno, sledeći put se ne ponavlja:
    vežba koju obrišeš iz kataloga neće se sama vratiti.
    """
    with engine.begin() as veza:
        dodaj_kolonu(veza, "vezbe_u_danu", "kilaza", "FLOAT")
        nova_jedinica = dodaj_kolonu(
            veza, "vezbe", "jedinica", "VARCHAR(20) NOT NULL DEFAULT 'ponavljanja'"
        )
        nova_tezina = dodaj_kolonu(
            veza, "vezbe", "sopstvena_tezina", "BOOLEAN NOT NULL DEFAULT 0"
        )
        prazan_katalog = veza.execute(text("SELECT COUNT(*) FROM vezbe")).scalar() == 0

        if nova_jedinica or prazan_katalog:
            upisi_pocetne_vezbe(veza)
        if nova_tezina or prazan_katalog:
            for naziv in SOPSTVENA_TEZINA:
                veza.execute(text(
                    "UPDATE vezbe SET sopstvena_tezina = 1 WHERE lower(naziv) = lower(:naziv)"
                ), {"naziv": naziv})


def upisi_pocetne_vezbe(veza):
    postojece = {
        naziv.casefold(): id_
        for id_, naziv in veza.execute(text("SELECT id, naziv FROM vezbe"))
    }
    for grupa, nazivi in POCETNE_VEZBE.items():
        for naziv in nazivi:
            podaci = {
                "naziv": naziv,
                "grupa": grupa,
                "jedinica": "sekunde" if naziv in NA_SEKUNDE else "ponavljanja",
            }
            if naziv.casefold() in postojece:  # već je u katalogu: samo dobija grupu
                podaci["id"] = postojece[naziv.casefold()]
                veza.execute(text(
                    "UPDATE vezbe SET kategorija = :grupa, jedinica = :jedinica WHERE id = :id"
                ), podaci)
            else:
                veza.execute(text(
                    "INSERT INTO vezbe (naziv, kategorija, jedinica) "
                    "VALUES (:naziv, :grupa, :jedinica)"
                ), podaci)
