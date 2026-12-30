from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import Response
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from bezbednost import (
    napravi_hes, napravi_token, otisak_lozinke, procitaj_token, proveri_lozinku
)
from database import Base, engine, SessionLocal
from katalog import GRUPE, pripremi_katalog, redosled
from pdf_izvestaj import napravi_pdf
import models
import schemas

Base.metadata.create_all(bind=engine)
pripremi_katalog(engine)

app = FastAPI()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Govori FastAPI-ju da token stiže u zaglavlju "Authorization: Bearer <token>"
# i da se dobija na adresi /prijava (zbog toga radi dugme Authorize u /docs)
oauth2_sema = OAuth2PasswordBearer(tokenUrl="prijava")
# Isto, ali ne prijavljuje grešku ako tokena nema (treba samo za prvi nalog)
oauth2_neobavezno = OAuth2PasswordBearer(tokenUrl="prijava", auto_error=False)


def trenutni_korisnik(
    token: str = Depends(oauth2_sema), db: Session = Depends(get_db)
) -> models.Korisnik:
    """Iz tokena pronalazi ko šalje zahtev. Ako token ne valja, vraća grešku 401."""
    greska = HTTPException(
        status_code=401,
        detail="Niste prijavljeni ili je prijava istekla",
        headers={"WWW-Authenticate": "Bearer"},
    )
    procitano = procitaj_token(token)
    if procitano is None:
        raise greska
    korisnik_id, korisnicko_ime, otisak = procitano
    korisnik = db.get(models.Korisnik, korisnik_id)
    # Nalog je možda obrisan posle prijave. Proverava se i ime, jer baza može
    # isti id kasnije da dodeli novom nalogu.
    if korisnik is None or korisnik.korisnicko_ime != korisnicko_ime:
        raise greska
    # Lozinka je promenjena posle prijave: stari token više ne važi
    if otisak_lozinke(korisnik.lozinka_hes) != otisak:
        raise greska
    return korisnik


def samo_trener(korisnik: models.Korisnik = Depends(trenutni_korisnik)) -> models.Korisnik:
    """Propušta samo trenera. Prijavljen klijent dobija grešku 403 (nema dozvolu)."""
    if korisnik.uloga != "trener":
        raise HTTPException(status_code=403, detail="Ovo može samo trener")
    return korisnik


def proveri_pristup(korisnik: models.Korisnik, klijent_id: int):
    """Trener sme do podataka svih klijenata, a klijent samo do svojih."""
    if korisnik.uloga == "trener":
        return
    if korisnik.klijent_id != klijent_id:
        raise HTTPException(status_code=403, detail="Nemate pristup ovim podacima")


# Pronalaze plan, dan, trening ili seriju i odmah proveravaju čiji su

def nadji_plan(db: Session, plan_id: int, korisnik: models.Korisnik) -> models.Plan:
    plan = db.get(models.Plan, plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan ne postoji")
    proveri_pristup(korisnik, plan.klijent_id)
    return plan


def nadji_dan(db: Session, dan_id: int, korisnik: models.Korisnik) -> models.DanPlana:
    dan = db.get(models.DanPlana, dan_id)
    if dan is None:
        raise HTTPException(status_code=404, detail="Dan ne postoji")
    proveri_pristup(korisnik, dan.plan.klijent_id)
    return dan


def nadji_trening(db: Session, trening_id: int, korisnik: models.Korisnik) -> models.Trening:
    trening = db.get(models.Trening, trening_id)
    if trening is None:
        raise HTTPException(status_code=404, detail="Trening ne postoji")
    proveri_pristup(korisnik, trening.klijent_id)
    return trening


def nadji_seriju(db: Session, serija_id: int, korisnik: models.Korisnik) -> models.SerijaTreninga:
    serija = db.get(models.SerijaTreninga, serija_id)
    if serija is None:
        raise HTTPException(status_code=404, detail="Serija ne postoji")
    proveri_pristup(korisnik, serija.trening.klijent_id)
    return serija


@app.get("/")
def pocetna():
    return {"poruka": "Aplikacija za trening radi!"}


@app.post("/klijenti", response_model=schemas.KlijentOut, dependencies=[Depends(samo_trener)])
def dodaj_klijenta(podaci: schemas.KlijentCreate, db: Session = Depends(get_db)):
    klijent = models.Klijent(**podaci.model_dump())
    db.add(klijent)
    db.commit()
    db.refresh(klijent)
    return klijent


@app.get("/klijenti", response_model=list[schemas.KlijentOut])
def svi_klijenti(
    db: Session = Depends(get_db),
    korisnik: models.Korisnik = Depends(trenutni_korisnik),
):
    upit = db.query(models.Klijent)
    if korisnik.uloga != "trener":  # klijent u spisku vidi samo sebe
        upit = upit.filter(models.Klijent.id == korisnik.klijent_id)
    return upit.all()


@app.post("/vezbe", response_model=schemas.VezbaOut, dependencies=[Depends(samo_trener)])
def dodaj_vezbu(podaci: schemas.VezbaCreate, db: Session = Depends(get_db)):
    postoji = db.query(models.Vezba).filter(models.Vezba.naziv == podaci.naziv).first()
    if postoji:
        raise HTTPException(status_code=400, detail="Vežba sa tim nazivom već postoji")
    vezba = models.Vezba(**podaci.model_dump())
    db.add(vezba)
    db.commit()
    db.refresh(vezba)
    return vezba


@app.get("/vezbe", response_model=list[schemas.VezbaOut], dependencies=[Depends(trenutni_korisnik)])
def sve_vezbe(db: Session = Depends(get_db)):
    return sorted(db.query(models.Vezba).all(), key=redosled)


@app.get("/grupe", response_model=list[str], dependencies=[Depends(trenutni_korisnik)])
def grupe_vezbi():
    """Grupe vežbi, redom kojim se prikazuju."""
    return GRUPE


@app.put("/vezbe/{vezba_id}", response_model=schemas.VezbaOut, dependencies=[Depends(samo_trener)])
def izmeni_vezbu(vezba_id: int, podaci: schemas.VezbaCreate, db: Session = Depends(get_db)):
    vezba = db.get(models.Vezba, vezba_id)
    if vezba is None:
        raise HTTPException(status_code=404, detail="Vežba ne postoji")
    zauzeto = (
        db.query(models.Vezba)
        .filter(models.Vezba.naziv == podaci.naziv, models.Vezba.id != vezba_id)
        .first()
    )
    if zauzeto:
        raise HTTPException(status_code=400, detail="Vežba sa tim nazivom već postoji")
    primeni_izmene(vezba, podaci)
    db.commit()
    db.refresh(vezba)
    return vezba


@app.delete("/vezbe/{vezba_id}", dependencies=[Depends(samo_trener)])
def obrisi_vezbu(vezba_id: int, db: Session = Depends(get_db)):
    vezba = db.get(models.Vezba, vezba_id)
    if vezba is None:
        raise HTTPException(status_code=404, detail="Vežba ne postoji")
    # Vežba koja se negde koristi ne sme da nestane, inače bi plan ili istorija ostali bez nje
    if db.query(models.VezbaUDanu).filter(models.VezbaUDanu.vezba_id == vezba_id).first():
        raise HTTPException(status_code=400, detail="Vežba je u nekom planu. Prvo je ukloni iz plana.")
    if db.query(models.SerijaTreninga).filter(models.SerijaTreninga.vezba_id == vezba_id).first():
        raise HTTPException(status_code=400, detail="Vežba je u upisanim treninzima, pa ne može da se obriše.")
    db.delete(vezba)
    db.commit()
    return {"poruka": "Vežba obrisana"}


@app.post("/planovi", response_model=schemas.PlanOut, dependencies=[Depends(samo_trener)])
def dodaj_plan(podaci: schemas.PlanCreate, db: Session = Depends(get_db)):
    klijent = db.get(models.Klijent, podaci.klijent_id)
    if klijent is None:
        raise HTTPException(status_code=404, detail="Klijent ne postoji")
    plan = models.Plan(**podaci.model_dump())
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan


@app.get("/planovi", response_model=list[schemas.PlanOut], dependencies=[Depends(samo_trener)])
def svi_planovi(db: Session = Depends(get_db)):
    return db.query(models.Plan).all()


@app.get("/klijenti/{klijent_id}/planovi", response_model=list[schemas.PlanOut])
def planovi_klijenta(
    klijent_id: int,
    db: Session = Depends(get_db),
    korisnik: models.Korisnik = Depends(trenutni_korisnik),
):
    proveri_pristup(korisnik, klijent_id)
    return db.query(models.Plan).filter(models.Plan.klijent_id == klijent_id).all()


@app.post("/planovi/{plan_id}/dani", response_model=schemas.DanOut, dependencies=[Depends(samo_trener)])
def dodaj_dan(plan_id: int, podaci: schemas.DanCreate, db: Session = Depends(get_db)):
    plan = db.get(models.Plan, plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan ne postoji")
    dan = models.DanPlana(plan_id=plan_id, **podaci.model_dump())
    db.add(dan)
    db.commit()
    db.refresh(dan)
    return dan


@app.get("/planovi/{plan_id}/dani", response_model=list[schemas.DanOut])
def dani_plana(
    plan_id: int,
    db: Session = Depends(get_db),
    korisnik: models.Korisnik = Depends(trenutni_korisnik),
):
    nadji_plan(db, plan_id, korisnik)
    return (
        db.query(models.DanPlana)
        .filter(models.DanPlana.plan_id == plan_id)
        .order_by(models.DanPlana.redni_broj)
        .all()
    )


@app.post("/dani/{dan_id}/vezbe", response_model=schemas.VezbaUDanuOut, dependencies=[Depends(samo_trener)])
def dodaj_vezbu_u_dan(dan_id: int, podaci: schemas.VezbaUDanuCreate, db: Session = Depends(get_db)):
    if db.get(models.DanPlana, dan_id) is None:
        raise HTTPException(status_code=404, detail="Dan ne postoji")
    if db.get(models.Vezba, podaci.vezba_id) is None:
        raise HTTPException(status_code=404, detail="Vežba ne postoji")
    stavka = models.VezbaUDanu(dan_id=dan_id, **podaci.model_dump())
    db.add(stavka)
    db.commit()
    db.refresh(stavka)
    return stavka


@app.get("/dani/{dan_id}/vezbe", response_model=list[schemas.VezbaUDanuOut])
def vezbe_u_danu(
    dan_id: int,
    db: Session = Depends(get_db),
    korisnik: models.Korisnik = Depends(trenutni_korisnik),
):
    return nadji_dan(db, dan_id, korisnik).vezbe


@app.get("/planovi/{plan_id}", response_model=schemas.PlanDetalj)
def ceo_plan(
    plan_id: int,
    db: Session = Depends(get_db),
    korisnik: models.Korisnik = Depends(trenutni_korisnik),
):
    return nadji_plan(db, plan_id, korisnik)


@app.get("/planovi/{plan_id}/danas", response_model=schemas.DanDetalj)
def dan_na_redu(
    plan_id: int,
    db: Session = Depends(get_db),
    korisnik: models.Korisnik = Depends(trenutni_korisnik),
):
    plan = nadji_plan(db, plan_id, korisnik)
    dani = plan.dani  # već poređani po redni_broj
    if not dani:
        raise HTTPException(status_code=404, detail="Plan nema nijedan dan")

    # Poslednji trening ovog klijenta odrađen po nekom danu iz ovog plana
    poslednji = (
        db.query(models.Trening)
        .join(models.DanPlana, models.Trening.dan_id == models.DanPlana.id)
        .filter(
            models.DanPlana.plan_id == plan_id,
            models.Trening.klijent_id == plan.klijent_id,
        )
        .order_by(models.Trening.datum.desc(), models.Trening.id.desc())
        .first()
    )
    if poslednji is None:
        return dani[0]  # još nije trenirao po ovom planu: kreće od prvog dana

    for i, dan in enumerate(dani):
        if dan.id == poslednji.dan_id:
            return dani[(i + 1) % len(dani)]  # posle poslednjeg dana opet prvi
    return dani[0]


@app.post("/treninzi", response_model=schemas.TreningOut)
def dodaj_trening(
    podaci: schemas.TreningCreate,
    db: Session = Depends(get_db),
    korisnik: models.Korisnik = Depends(trenutni_korisnik),
):
    proveri_pristup(korisnik, podaci.klijent_id)
    if db.get(models.Klijent, podaci.klijent_id) is None:
        raise HTTPException(status_code=404, detail="Klijent ne postoji")
    dan = nadji_dan(db, podaci.dan_id, korisnik)
    if dan.plan.klijent_id != podaci.klijent_id:
        raise HTTPException(status_code=400, detail="Dan nije iz plana ovog klijenta")
    trening = models.Trening(**podaci.model_dump())
    db.add(trening)
    db.commit()
    db.refresh(trening)
    return trening


@app.get("/klijenti/{klijent_id}/treninzi", response_model=list[schemas.TreningOut])
def treninzi_klijenta(
    klijent_id: int,
    db: Session = Depends(get_db),
    korisnik: models.Korisnik = Depends(trenutni_korisnik),
):
    proveri_pristup(korisnik, klijent_id)
    return (
        db.query(models.Trening)
        .filter(models.Trening.klijent_id == klijent_id)
        .order_by(models.Trening.datum.desc(), models.Trening.id.desc())
        .all()
    )


@app.post("/treninzi/{trening_id}/serije", response_model=schemas.SerijaOut)
def dodaj_seriju(
    trening_id: int, podaci: schemas.SerijaCreate,
    db: Session = Depends(get_db),
    korisnik: models.Korisnik = Depends(trenutni_korisnik),
):
    nadji_trening(db, trening_id, korisnik)
    if db.get(models.Vezba, podaci.vezba_id) is None:
        raise HTTPException(status_code=404, detail="Vežba ne postoji")
    serija = models.SerijaTreninga(trening_id=trening_id, **podaci.model_dump())
    db.add(serija)
    db.commit()
    db.refresh(serija)
    return serija


@app.get("/treninzi/{trening_id}/serije", response_model=list[schemas.SerijaOut])
def serije_treninga(
    trening_id: int,
    db: Session = Depends(get_db),
    korisnik: models.Korisnik = Depends(trenutni_korisnik),
):
    nadji_trening(db, trening_id, korisnik)
    return (
        db.query(models.SerijaTreninga)
        .filter(models.SerijaTreninga.trening_id == trening_id)
        .order_by(models.SerijaTreninga.vezba_id, models.SerijaTreninga.redni_broj)
        .all()
    )


@app.get("/treninzi/{trening_id}", response_model=schemas.TreningGrupisan)
def ceo_trening(
    trening_id: int,
    db: Session = Depends(get_db),
    korisnik: models.Korisnik = Depends(trenutni_korisnik),
):
    trening = nadji_trening(db, trening_id, korisnik)

    grupe = {}
    for serija in trening.serije:
        if serija.vezba_id not in grupe:
            grupe[serija.vezba_id] = {"vezba": serija.vezba, "serije": []}
        grupe[serija.vezba_id]["serije"].append(serija)

    osnova = schemas.TreningOut.model_validate(trening).model_dump()
    vezbe = sorted(grupe.values(), key=lambda grupa: redosled(grupa["vezba"]))
    return {**osnova, "vezbe": vezbe}


@app.get("/klijenti/{klijent_id}/istorija/{vezba_id}", response_model=schemas.IstorijaVezbe)
def istorija_vezbe(
    klijent_id: int, vezba_id: int, limit: int = 5,
    db: Session = Depends(get_db),
    korisnik: models.Korisnik = Depends(trenutni_korisnik),
):
    proveri_pristup(korisnik, klijent_id)
    if db.get(models.Klijent, klijent_id) is None:
        raise HTTPException(status_code=404, detail="Klijent ne postoji")
    vezba = db.get(models.Vezba, vezba_id)
    if vezba is None:
        raise HTTPException(status_code=404, detail="Vežba ne postoji")

    treninzi = (
        db.query(models.Trening)
        .join(models.SerijaTreninga)
        .filter(
            models.Trening.klijent_id == klijent_id,
            models.SerijaTreninga.vezba_id == vezba_id,
        )
        .distinct()
        .order_by(models.Trening.datum.desc(), models.Trening.id.desc())
        .limit(limit)
        .all()
    )

    istorija = []
    for trening in treninzi:
        serije = [s for s in trening.serije if s.vezba_id == vezba_id]
        istorija.append({"trening_id": trening.id, "datum": trening.datum, "serije": serije})

    return {"vezba": vezba, "treninzi": istorija}


@app.get("/planovi/{plan_id}/pdf")
def plan_pdf(
    plan_id: int,
    db: Session = Depends(get_db),
    korisnik: models.Korisnik = Depends(trenutni_korisnik),
):
    plan = nadji_plan(db, plan_id, korisnik)
    klijent = db.get(models.Klijent, plan.klijent_id)
    sadrzaj = napravi_pdf(plan, klijent)
    return Response(
        content=sadrzaj,
        media_type="application/pdf",
        headers={"Content-Disposition": 'inline; filename="plan.pdf"'},
    )


def primeni_izmene(objekat, podaci):
    for polje, vrednost in podaci.model_dump(exclude_unset=True).items():
        setattr(objekat, polje, vrednost)


@app.patch("/klijenti/{klijent_id}", response_model=schemas.KlijentOut, dependencies=[Depends(samo_trener)])
def izmeni_klijenta(klijent_id: int, podaci: schemas.KlijentUpdate, db: Session = Depends(get_db)):
    klijent = db.get(models.Klijent, klijent_id)
    if klijent is None:
        raise HTTPException(status_code=404, detail="Klijent ne postoji")
    primeni_izmene(klijent, podaci)
    db.commit()
    db.refresh(klijent)
    return klijent


@app.patch("/planovi/{plan_id}", response_model=schemas.PlanOut, dependencies=[Depends(samo_trener)])
def izmeni_plan(plan_id: int, podaci: schemas.PlanUpdate, db: Session = Depends(get_db)):
    plan = db.get(models.Plan, plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan ne postoji")
    primeni_izmene(plan, podaci)
    db.commit()
    db.refresh(plan)
    return plan


@app.patch("/treninzi/{trening_id}", response_model=schemas.TreningOut)
def izmeni_trening(
    trening_id: int, podaci: schemas.TreningUpdate,
    db: Session = Depends(get_db),
    korisnik: models.Korisnik = Depends(trenutni_korisnik),
):
    trening = nadji_trening(db, trening_id, korisnik)
    primeni_izmene(trening, podaci)
    db.commit()
    db.refresh(trening)
    return trening


@app.put("/treninzi/{trening_id}", response_model=schemas.TreningOut)
def ispravi_trening(
    trening_id: int, podaci: schemas.TreningIzmena,
    db: Session = Depends(get_db),
    korisnik: models.Korisnik = Depends(trenutni_korisnik),
):
    """Zamenjuje ceo trening ispravljenim: podatke o treningu i sve serije."""
    trening = nadji_trening(db, trening_id, korisnik)
    dan = nadji_dan(db, podaci.dan_id, korisnik)
    if dan.plan.klijent_id != trening.klijent_id:
        raise HTTPException(status_code=400, detail="Dan nije iz plana ovog klijenta")
    for vezba_id in {s.vezba_id for s in podaci.serije}:
        if db.get(models.Vezba, vezba_id) is None:
            raise HTTPException(status_code=404, detail="Vežba ne postoji")

    for polje, vrednost in podaci.model_dump(exclude={"serije"}).items():
        setattr(trening, polje, vrednost)
    obrisi_serije_treninga(db, trening_id)
    for serija in podaci.serije:
        db.add(models.SerijaTreninga(trening_id=trening_id, **serija.model_dump()))
    # Jedan commit za sve: ili se sačuva cela ispravka, ili ostaje sve po starom
    db.commit()
    db.refresh(trening)
    return trening


def obrisi_serije_treninga(db: Session, trening_id: int):
    db.query(models.SerijaTreninga).filter(
        models.SerijaTreninga.trening_id == trening_id
    ).delete()


@app.delete("/treninzi/{trening_id}")
def obrisi_trening(
    trening_id: int,
    db: Session = Depends(get_db),
    korisnik: models.Korisnik = Depends(trenutni_korisnik),
):
    trening = nadji_trening(db, trening_id, korisnik)
    obrisi_serije_treninga(db, trening_id)
    db.delete(trening)
    db.commit()
    return {"poruka": "Trening obrisan"}


@app.patch("/serije/{serija_id}", response_model=schemas.SerijaOut)
def izmeni_seriju(
    serija_id: int, podaci: schemas.SerijaUpdate,
    db: Session = Depends(get_db),
    korisnik: models.Korisnik = Depends(trenutni_korisnik),
):
    serija = nadji_seriju(db, serija_id, korisnik)
    primeni_izmene(serija, podaci)
    db.commit()
    db.refresh(serija)
    return serija


@app.delete("/serije/{serija_id}")
def obrisi_seriju(
    serija_id: int,
    db: Session = Depends(get_db),
    korisnik: models.Korisnik = Depends(trenutni_korisnik),
):
    serija = nadji_seriju(db, serija_id, korisnik)
    db.delete(serija)
    db.commit()
    return {"poruka": "Serija obrisana"}


@app.post("/planovi/{plan_id}/kopiraj", response_model=schemas.PlanOut, dependencies=[Depends(samo_trener)])
def kopiraj_plan(plan_id: int, podaci: schemas.PlanKopija, db: Session = Depends(get_db)):
    original = db.get(models.Plan, plan_id)
    if original is None:
        raise HTTPException(status_code=404, detail="Plan ne postoji")
    if db.get(models.Klijent, podaci.klijent_id) is None:
        raise HTTPException(status_code=404, detail="Klijent ne postoji")

    novi = models.Plan(
        naziv=podaci.naziv or original.naziv,
        klijent_id=podaci.klijent_id,
    )
    db.add(novi)
    db.flush()

    for dan in original.dani:
        novi_dan = models.DanPlana(
            plan_id=novi.id, naziv=dan.naziv, redni_broj=dan.redni_broj
        )
        db.add(novi_dan)
        db.flush()
        for stavka in dan.vezbe:
            db.add(models.VezbaUDanu(dan_id=novi_dan.id, vezba_id=stavka.vezba_id))

    db.commit()
    db.refresh(novi)
    return novi

@app.patch("/dani/{dan_id}", response_model=schemas.DanOut, dependencies=[Depends(samo_trener)])
def izmeni_dan(dan_id: int, podaci: schemas.DanUpdate, db: Session = Depends(get_db)):
    dan = db.get(models.DanPlana, dan_id)
    if dan is None:
        raise HTTPException(status_code=404, detail="Dan ne postoji")
    primeni_izmene(dan, podaci)
    db.commit()
    db.refresh(dan)
    return dan


@app.delete("/dani/{dan_id}", dependencies=[Depends(samo_trener)])
def obrisi_dan(dan_id: int, db: Session = Depends(get_db)):
    dan = db.get(models.DanPlana, dan_id)
    if dan is None:
        raise HTTPException(status_code=404, detail="Dan ne postoji")
    ima_treninge = db.query(models.Trening).filter(models.Trening.dan_id == dan_id).first()
    if ima_treninge:
        raise HTTPException(
            status_code=400,
            detail="Dan ima upisane treninge i ne može da se obriše. Napravi novi plan.",
        )
    db.query(models.VezbaUDanu).filter(models.VezbaUDanu.dan_id == dan_id).delete()
    db.delete(dan)
    db.commit()
    return {"poruka": "Dan obrisan"}


@app.delete("/vezbe-u-danu/{stavka_id}", dependencies=[Depends(samo_trener)])
def ukloni_vezbu_iz_dana(stavka_id: int, db: Session = Depends(get_db)):
    stavka = db.get(models.VezbaUDanu, stavka_id)
    if stavka is None:
        raise HTTPException(status_code=404, detail="Stavka ne postoji")
    db.delete(stavka)
    db.commit()
    return {"poruka": "Vežba uklonjena iz dana"}


def obrisi_plan_sa_sadrzajem(db: Session, plan):
    dani = db.query(models.DanPlana).filter(models.DanPlana.plan_id == plan.id).all()
    for dan in dani:
        db.query(models.VezbaUDanu).filter(models.VezbaUDanu.dan_id == dan.id).delete()
        db.delete(dan)
    db.delete(plan)


@app.delete("/planovi/{plan_id}", dependencies=[Depends(samo_trener)])
def obrisi_plan(plan_id: int, db: Session = Depends(get_db)):
    plan = db.get(models.Plan, plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan ne postoji")
    dani_ids = [
        d.id for d in db.query(models.DanPlana).filter(models.DanPlana.plan_id == plan_id).all()
    ]
    if dani_ids:
        ima_treninge = (
            db.query(models.Trening).filter(models.Trening.dan_id.in_(dani_ids)).first()
        )
        if ima_treninge:
            raise HTTPException(
                status_code=400,
                detail="Po ovom planu su već upisani treninzi, pa ne može da se obriše.",
            )
    obrisi_plan_sa_sadrzajem(db, plan)
    db.commit()
    return {"poruka": "Plan obrisan"}


@app.delete("/klijenti/{klijent_id}", dependencies=[Depends(samo_trener)])
def obrisi_klijenta(klijent_id: int, db: Session = Depends(get_db)):
    klijent = db.get(models.Klijent, klijent_id)
    if klijent is None:
        raise HTTPException(status_code=404, detail="Klijent ne postoji")

    treninzi = db.query(models.Trening).filter(models.Trening.klijent_id == klijent_id).all()
    for trening in treninzi:
        obrisi_serije_treninga(db, trening.id)
        db.delete(trening)

    planovi = db.query(models.Plan).filter(models.Plan.klijent_id == klijent_id).all()
    for plan in planovi:
        obrisi_plan_sa_sadrzajem(db, plan)

    # Ako klijent ima nalog za prijavu, briše se i nalog
    db.query(models.Korisnik).filter(models.Korisnik.klijent_id == klijent_id).delete()

    db.delete(klijent)
    db.commit()
    return {"poruka": "Klijent i svi njegovi podaci obrisani"}


@app.post("/korisnici", response_model=schemas.KorisnikOut)
def napravi_nalog(
    podaci: schemas.KorisnikCreate,
    token: str | None = Depends(oauth2_neobavezno),
    db: Session = Depends(get_db),
):
    # Naloge pravi samo trener. Izuzetak: dok u bazi nema nijednog trenera, prvi
    # nalog trenera može da se napravi bez prijave (inače niko ne bi mogao da uđe).
    ima_trenera = db.query(models.Korisnik).filter(models.Korisnik.uloga == "trener").first()
    if ima_trenera or podaci.uloga != "trener":
        samo_trener(trenutni_korisnik(token or "", db))

    zauzeto = (
        db.query(models.Korisnik)
        .filter(models.Korisnik.korisnicko_ime == podaci.korisnicko_ime)
        .first()
    )
    if zauzeto:
        raise HTTPException(status_code=400, detail="Korisničko ime je zauzeto")

    if podaci.uloga == "trener":
        if podaci.klijent_id is not None:
            raise HTTPException(status_code=400, detail="Nalog trenera ne sme biti vezan za klijenta")
    else:
        if podaci.klijent_id is None:
            raise HTTPException(status_code=400, detail="Nalog klijenta mora imati klijent_id")
        if db.get(models.Klijent, podaci.klijent_id) is None:
            raise HTTPException(status_code=404, detail="Klijent ne postoji")
        ima_nalog = (
            db.query(models.Korisnik)
            .filter(models.Korisnik.klijent_id == podaci.klijent_id)
            .first()
        )
        if ima_nalog:
            raise HTTPException(status_code=400, detail="Ovaj klijent već ima nalog")

    korisnik = models.Korisnik(
        korisnicko_ime=podaci.korisnicko_ime,
        lozinka_hes=napravi_hes(podaci.lozinka),  # u bazu ide samo heš
        uloga=podaci.uloga,
        klijent_id=podaci.klijent_id,
    )
    db.add(korisnik)
    db.commit()
    db.refresh(korisnik)
    return korisnik


@app.get("/korisnici", response_model=list[schemas.KorisnikOut], dependencies=[Depends(samo_trener)])
def svi_nalozi(db: Session = Depends(get_db)):
    return db.query(models.Korisnik).all()


@app.post("/prijava", response_model=schemas.Token)
def prijava(forma: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    korisnik = (
        db.query(models.Korisnik)
        .filter(models.Korisnik.korisnicko_ime == forma.username)
        .first()
    )
    # Ista poruka za pogrešno ime i pogrešnu lozinku, da se ne otkrije koja imena postoje
    if korisnik is None or not proveri_lozinku(forma.password, korisnik.lozinka_hes):
        raise HTTPException(
            status_code=401,
            detail="Pogrešno korisničko ime ili lozinka",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = napravi_token(korisnik.id, korisnik.korisnicko_ime, korisnik.lozinka_hes)
    return {"access_token": token, "token_type": "bearer"}


@app.get("/ja", response_model=schemas.KorisnikOut)
def ko_sam_ja(korisnik: models.Korisnik = Depends(trenutni_korisnik)):
    return korisnik


@app.put("/ja/lozinka", response_model=schemas.Token)
def promeni_svoju_lozinku(
    podaci: schemas.PromenaLozinke,
    db: Session = Depends(get_db),
    korisnik: models.Korisnik = Depends(trenutni_korisnik),
):
    # Sadašnja lozinka se traži da je ne bi promenio neko ko nađe otvorenu aplikaciju.
    # Greška je 400, a ne 401, jer 401 u aplikaciji znači "odjavi me".
    if not proveri_lozinku(podaci.stara, korisnik.lozinka_hes):
        raise HTTPException(status_code=400, detail="Sadašnja lozinka nije tačna")
    if podaci.nova == podaci.stara:
        raise HTTPException(status_code=400, detail="Nova lozinka je ista kao sadašnja")
    korisnik.lozinka_hes = napravi_hes(podaci.nova)
    db.commit()
    db.refresh(korisnik)
    # Stari tokeni više ne važe, pa odmah dobija nov da ne bi morao ponovo da se prijavi
    token = napravi_token(korisnik.id, korisnik.korisnicko_ime, korisnik.lozinka_hes)
    return {"access_token": token, "token_type": "bearer"}


@app.put("/korisnici/{korisnik_id}/lozinka", dependencies=[Depends(samo_trener)])
def postavi_lozinku_klijentu(
    korisnik_id: int, podaci: schemas.NovaLozinka, db: Session = Depends(get_db)
):
    korisnik = db.get(models.Korisnik, korisnik_id)
    if korisnik is None:
        raise HTTPException(status_code=404, detail="Nalog ne postoji")
    if korisnik.uloga != "klijent":
        raise HTTPException(status_code=400, detail="Trener svoju lozinku menja na stranici Promena lozinke")
    korisnik.lozinka_hes = napravi_hes(podaci.nova)
    db.commit()
    return {"poruka": "Lozinka postavljena"}


app.mount("/app", StaticFiles(directory="frontend", html=True), name="frontend")