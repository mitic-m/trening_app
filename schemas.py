from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from katalog import GRUPE


class KlijentCreate(BaseModel):
    ime: str
    prezime: str
    datum_rodjenja: date


class KlijentOut(KlijentCreate):
    id: int

    model_config = ConfigDict(from_attributes=True)


class VezbaCreate(BaseModel):
    naziv: str = Field(min_length=1, max_length=100)
    kategorija: str
    jedinica: Literal["ponavljanja", "sekunde"] = "ponavljanja"
    sopstvena_tezina: bool = False

    @field_validator("kategorija")
    @classmethod
    def poznata_grupa(cls, vrednost: str) -> str:
        if vrednost not in GRUPE:
            raise ValueError("Nepoznata grupa vežbi")
        return vrednost


class VezbaOut(BaseModel):
    id: int
    naziv: str
    kategorija: str | None
    jedinica: str
    sopstvena_tezina: bool

    model_config = ConfigDict(from_attributes=True)


class PlanCreate(BaseModel):
    naziv: str
    klijent_id: int


class PlanOut(PlanCreate):
    id: int

    model_config = ConfigDict(from_attributes=True)


class DanCreate(BaseModel):
    naziv: str
    redni_broj: int


class DanOut(DanCreate):
    id: int
    plan_id: int

    model_config = ConfigDict(from_attributes=True)


class VezbaUDanuCreate(BaseModel):
    vezba_id: int


class VezbaUDanuOut(VezbaUDanuCreate):
    id: int
    dan_id: int

    model_config = ConfigDict(from_attributes=True)


class VezbaUDanuDetalj(BaseModel):
    id: int
    vezba: VezbaOut

    model_config = ConfigDict(from_attributes=True)


class DanDetalj(BaseModel):
    id: int
    naziv: str
    redni_broj: int
    vezbe: list[VezbaUDanuDetalj]

    model_config = ConfigDict(from_attributes=True)


class PlanDetalj(BaseModel):
    id: int
    naziv: str
    klijent_id: int
    dani: list[DanDetalj]

    model_config = ConfigDict(from_attributes=True)


class TreningCreate(BaseModel):
    klijent_id: int
    dan_id: int
    datum: date
    osecaj_pri_dolasku: int = Field(ge=1, le=5)
    osecaj_tokom: int = Field(ge=1, le=5)
    komentar: str | None = None


class TreningOut(TreningCreate):
    id: int

    model_config = ConfigDict(from_attributes=True)


class SerijaCreate(BaseModel):
    vezba_id: int
    redni_broj: int
    kilaza: float
    ponavljanja: int


class TreningIzmena(BaseModel):
    # Ceo ispravljen trening: nove serije zamenjuju sve stare
    dan_id: int
    datum: date
    osecaj_pri_dolasku: int = Field(ge=1, le=5)
    osecaj_tokom: int = Field(ge=1, le=5)
    komentar: str | None = None
    serije: list[SerijaCreate] = Field(min_length=1)


class SerijaOut(SerijaCreate):
    id: int
    trening_id: int

    model_config = ConfigDict(from_attributes=True)


class SerijaDetalj(BaseModel):
    id: int
    redni_broj: int
    kilaza: float
    ponavljanja: int
    vezba: VezbaOut

    model_config = ConfigDict(from_attributes=True)


class TreningDetalj(TreningOut):
    serije: list[SerijaDetalj]


class SerijaKratko(BaseModel):
    redni_broj: int
    kilaza: float
    ponavljanja: int

    model_config = ConfigDict(from_attributes=True)


class VezbaSaSerijama(BaseModel):
    vezba: VezbaOut
    serije: list[SerijaKratko]


class TreningGrupisan(TreningOut):
    vezbe: list[VezbaSaSerijama]


class IstorijaTreninga(BaseModel):
    trening_id: int
    datum: date
    serije: list[SerijaKratko]


class IstorijaVezbe(BaseModel):
    vezba: VezbaOut
    treninzi: list[IstorijaTreninga]


class KlijentUpdate(BaseModel):
    ime: str | None = None
    prezime: str | None = None
    datum_rodjenja: date | None = None


class PlanUpdate(BaseModel):
    naziv: str | None = None


class TreningUpdate(BaseModel):
    datum: date | None = None
    osecaj_pri_dolasku: int | None = Field(default=None, ge=1, le=5)
    osecaj_tokom: int | None = Field(default=None, ge=1, le=5)
    komentar: str | None = None


class SerijaUpdate(BaseModel):
    redni_broj: int | None = None
    kilaza: float | None = None
    ponavljanja: int | None = None


class PlanKopija(BaseModel):
    klijent_id: int
    naziv: str | None = None


class DanUpdate(BaseModel):
    naziv: str | None = None
    redni_broj: int | None = None


class KorisnikCreate(BaseModel):
    korisnicko_ime: str = Field(min_length=3, max_length=50)
    lozinka: str = Field(min_length=8)
    uloga: Literal["trener", "klijent"]
    klijent_id: int | None = None


class PromenaLozinke(BaseModel):
    # Svako menja svoju lozinku, uz potvrdu sadašnjom
    stara: str
    nova: str = Field(min_length=8)


class NovaLozinka(BaseModel):
    # Trener postavlja novu lozinku klijentu koji je svoju zaboravio
    nova: str = Field(min_length=8)


class KorisnikOut(BaseModel):
    # Namerno bez lozinke i heša: to se nikad ne vraća iz API-ja
    id: int
    korisnicko_ime: str
    uloga: str
    klijent_id: int | None

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str
