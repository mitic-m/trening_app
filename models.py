from datetime import date
from sqlalchemy import String, Date, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base
from katalog import redosled


class Klijent(Base):
    __tablename__ = "klijenti"

    id: Mapped[int] = mapped_column(primary_key=True)
    ime: Mapped[str] = mapped_column(String(100))
    prezime: Mapped[str] = mapped_column(String(100))
    datum_rodjenja: Mapped[date] = mapped_column(Date)


class Korisnik(Base):
    """Nalog za prijavu u aplikaciju: trener ili klijent."""

    __tablename__ = "korisnici"

    id: Mapped[int] = mapped_column(primary_key=True)
    korisnicko_ime: Mapped[str] = mapped_column(String(50), unique=True)
    lozinka_hes: Mapped[str] = mapped_column(String(255))
    uloga: Mapped[str] = mapped_column(String(20))  # "trener" ili "klijent"
    # Samo nalog klijenta je vezan za klijenta; trener nema klijent_id
    klijent_id: Mapped[int | None] = mapped_column(
        ForeignKey("klijenti.id"), unique=True, default=None
    )


class Vezba(Base):
    __tablename__ = "vezbe"

    id: Mapped[int] = mapped_column(primary_key=True)
    naziv: Mapped[str] = mapped_column(String(100), unique=True)
    kategorija: Mapped[str | None] = mapped_column(String(50), default=None)  # jedna od katalog.GRUPE
    # "ponavljanja" ili "sekunde" (npr. plank). Kod sekundi polja "ponavljanja"
    # u planu i serijama znače broj sekundi.
    jedinica: Mapped[str] = mapped_column(String(20), default="ponavljanja", server_default="ponavljanja")
    # True za zgib, sklekove...: kilaža je dodatni teg, a bez nje je bodyweight
    sopstvena_tezina: Mapped[bool] = mapped_column(default=False, server_default="0")


class Plan(Base):
    __tablename__ = "planovi"

    id: Mapped[int] = mapped_column(primary_key=True)
    naziv: Mapped[str] = mapped_column(String(100))
    klijent_id: Mapped[int] = mapped_column(ForeignKey("klijenti.id"))

    dani: Mapped[list["DanPlana"]] = relationship(
        back_populates="plan", order_by="DanPlana.redni_broj"
    )


class DanPlana(Base):
    __tablename__ = "dani_plana"

    id: Mapped[int] = mapped_column(primary_key=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("planovi.id"))
    naziv: Mapped[str] = mapped_column(String(100))
    redni_broj: Mapped[int]

    plan: Mapped["Plan"] = relationship(back_populates="dani")
    stavke: Mapped[list["VezbaUDanu"]] = relationship(back_populates="dan")

    @property
    def vezbe(self) -> list["VezbaUDanu"]:
        """Vežbe dana, uvek složene po grupama (vidi katalog.GRUPE)."""
        return sorted(self.stavke, key=lambda stavka: redosled(stavka.vezba))


class VezbaUDanu(Base):
    __tablename__ = "vezbe_u_danu"

    id: Mapped[int] = mapped_column(primary_key=True)
    dan_id: Mapped[int] = mapped_column(ForeignKey("dani_plana.id"))
    vezba_id: Mapped[int] = mapped_column(ForeignKey("vezbe.id"))
    # Plan je samo spisak vežbi, pa se ove tri kolone više ne koriste (serije, ponavljanja
    # i kilaža se upisuju na treningu). Ostale su zbog planova koji su ih ranije imali.
    serije: Mapped[int] = mapped_column(default=0)
    ponavljanja: Mapped[int] = mapped_column(default=0)
    kilaza: Mapped[float | None] = mapped_column(default=None)

    dan: Mapped["DanPlana"] = relationship(back_populates="stavke")
    vezba: Mapped["Vezba"] = relationship()

class Trening(Base):
    __tablename__ = "treninzi"

    id: Mapped[int] = mapped_column(primary_key=True)
    klijent_id: Mapped[int] = mapped_column(ForeignKey("klijenti.id"))
    dan_id: Mapped[int] = mapped_column(ForeignKey("dani_plana.id"))
    datum: Mapped[date] = mapped_column(Date)
    osecaj_pri_dolasku: Mapped[int]
    osecaj_tokom: Mapped[int]
    komentar: Mapped[str | None]
    serije: Mapped[list["SerijaTreninga"]] = relationship(
        back_populates="trening",
        order_by=lambda: [SerijaTreninga.vezba_id, SerijaTreninga.redni_broj],
    )


class SerijaTreninga(Base):
    __tablename__ = "serije_treninga"

    id: Mapped[int] = mapped_column(primary_key=True)
    trening_id: Mapped[int] = mapped_column(ForeignKey("treninzi.id"))
    vezba_id: Mapped[int] = mapped_column(ForeignKey("vezbe.id"))
    redni_broj: Mapped[int]
    kilaza: Mapped[float]
    ponavljanja: Mapped[int]
    trening: Mapped["Trening"] = relationship(back_populates="serije")
    vezba: Mapped["Vezba"] = relationship()