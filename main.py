from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import Response
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from bezbednost import napravi_hes, napravi_token, procitaj_token, proveri_lozinku
from database import Base, engine, SessionLocal
from pdf_izvestaj import napravi_pdf
import models
import schemas

Base.metadata.create_all(bind=engine)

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


def trenutni_korisnik(
    token: str = Depends(oauth2_sema), db: Session = Depends(get_db)
) -> models.Korisnik:
    """Iz tokena pronalazi ko šalje zahtev. Ako token ne valja, vraća grešku 401."""
    greska = HTTPException(
        status_code=401,
        detail="Niste prijavljeni ili je prijava istekla",
        headers={"WWW-Authenticate": "Bearer"},
    )
    korisnik_id = procitaj_token(token)
    if korisnik_id is None:
        raise greska
    korisnik = db.get(models.Korisnik, korisnik_id)
    if korisnik is None:  # npr. nalog je obrisan posle prijave
        raise greska
    return korisnik


@app.get("/")
def pocetna():
    return {"poruka": "Aplikacija za trening radi!"}


@app.post("/klijenti", response_model=schemas.KlijentOut)
def dodaj_klijenta(podaci: schemas.KlijentCreate, db: Session = Depends(get_db)):
    klijent = models.Klijent(**podaci.model_dump())
    db.add(klijent)
    db.commit()
    db.refresh(klijent)
    return klijent


@app.get("/klijenti", response_model=list[schemas.KlijentOut])
def svi_klijenti(db: Session = Depends(get_db)):
    return db.query(models.Klijent).all()


@app.post("/vezbe", response_model=schemas.VezbaOut)
def dodaj_vezbu(podaci: schemas.VezbaCreate, db: Session = Depends(get_db)):
    postoji = db.query(models.Vezba).filter(models.Vezba.naziv == podaci.naziv).first()
    if postoji:
        raise HTTPException(status_code=400, detail="Vežba sa tim nazivom već postoji")
    vezba = models.Vezba(**podaci.model_dump())
    db.add(vezba)
    db.commit()
    db.refresh(vezba)
    return vezba


@app.get("/vezbe", response_model=list[schemas.VezbaOut])
def sve_vezbe(db: Session = Depends(get_db)):
    return db.query(models.Vezba).all()


@app.delete("/vezbe/{vezba_id}")
def obrisi_vezbu(vezba_id: int, db: Session = Depends(get_db)):
    vezba = db.get(models.Vezba, vezba_id)
    if vezba is None:
        raise HTTPException(status_code=404, detail="Vežba ne postoji")
    db.delete(vezba)
    db.commit()
    return {"poruka": "Vežba obrisana"}


@app.post("/planovi", response_model=schemas.PlanOut)
def dodaj_plan(podaci: schemas.PlanCreate, db: Session = Depends(get_db)):
    klijent = db.get(models.Klijent, podaci.klijent_id)
    if klijent is None:
        raise HTTPException(status_code=404, detail="Klijent ne postoji")
    plan = models.Plan(**podaci.model_dump())
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan


@app.get("/planovi", response_model=list[schemas.PlanOut])
def svi_planovi(db: Session = Depends(get_db)):
    return db.query(models.Plan).all()


@app.get("/klijenti/{klijent_id}/planovi", response_model=list[schemas.PlanOut])
def planovi_klijenta(klijent_id: int, db: Session = Depends(get_db)):
    return db.query(models.Plan).filter(models.Plan.klijent_id == klijent_id).all()


@app.post("/planovi/{plan_id}/dani", response_model=schemas.DanOut)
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
def dani_plana(plan_id: int, db: Session = Depends(get_db)):
    return (
        db.query(models.DanPlana)
        .filter(models.DanPlana.plan_id == plan_id)
        .order_by(models.DanPlana.redni_broj)
        .all()
    )


@app.post("/dani/{dan_id}/vezbe", response_model=schemas.VezbaUDanuOut)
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
def vezbe_u_danu(dan_id: int, db: Session = Depends(get_db)):
    return db.query(models.VezbaUDanu).filter(models.VezbaUDanu.dan_id == dan_id).all()


@app.get("/planovi/{plan_id}", response_model=schemas.PlanDetalj)
def ceo_plan(plan_id: int, db: Session = Depends(get_db)):
    plan = db.get(models.Plan, plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan ne postoji")
    return plan


@app.get("/planovi/{plan_id}/danas", response_model=schemas.DanDetalj)
def dan_na_redu(plan_id: int, db: Session = Depends(get_db)):
    plan = db.get(models.Plan, plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan ne postoji")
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
def dodaj_trening(podaci: schemas.TreningCreate, db: Session = Depends(get_db)):
    if db.get(models.Klijent, podaci.klijent_id) is None:
        raise HTTPException(status_code=404, detail="Klijent ne postoji")
    if db.get(models.DanPlana, podaci.dan_id) is None:
        raise HTTPException(status_code=404, detail="Dan ne postoji")
    trening = models.Trening(**podaci.model_dump())
    db.add(trening)
    db.commit()
    db.refresh(trening)
    return trening


@app.get("/klijenti/{klijent_id}/treninzi", response_model=list[schemas.TreningOut])
def treninzi_klijenta(klijent_id: int, db: Session = Depends(get_db)):
    return (
        db.query(models.Trening)
        .filter(models.Trening.klijent_id == klijent_id)
        .order_by(models.Trening.datum.desc(), models.Trening.id.desc())
        .all()
    )


@app.post("/treninzi/{trening_id}/serije", response_model=schemas.SerijaOut)
def dodaj_seriju(trening_id: int, podaci: schemas.SerijaCreate, db: Session = Depends(get_db)):
    if db.get(models.Trening, trening_id) is None:
        raise HTTPException(status_code=404, detail="Trening ne postoji")
    if db.get(models.Vezba, podaci.vezba_id) is None:
        raise HTTPException(status_code=404, detail="Vežba ne postoji")
    serija = models.SerijaTreninga(trening_id=trening_id, **podaci.model_dump())
    db.add(serija)
    db.commit()
    db.refresh(serija)
    return serija


@app.get("/treninzi/{trening_id}/serije", response_model=list[schemas.SerijaOut])
def serije_treninga(trening_id: int, db: Session = Depends(get_db)):
    return (
        db.query(models.SerijaTreninga)
        .filter(models.SerijaTreninga.trening_id == trening_id)
        .order_by(models.SerijaTreninga.vezba_id, models.SerijaTreninga.redni_broj)
        .all()
    )


@app.get("/treninzi/{trening_id}", response_model=schemas.TreningGrupisan)
def ceo_trening(trening_id: int, db: Session = Depends(get_db)):
    trening = db.get(models.Trening, trening_id)
    if trening is None:
        raise HTTPException(status_code=404, detail="Trening ne postoji")

    grupe = {}
    for serija in trening.serije:
        if serija.vezba_id not in grupe:
            grupe[serija.vezba_id] = {"vezba": serija.vezba, "serije": []}
        grupe[serija.vezba_id]["serije"].append(serija)

    osnova = schemas.TreningOut.model_validate(trening).model_dump()
    return {**osnova, "vezbe": list(grupe.values())}


@app.get("/klijenti/{klijent_id}/istorija/{vezba_id}", response_model=schemas.IstorijaVezbe)
def istorija_vezbe(klijent_id: int, vezba_id: int, limit: int = 5, db: Session = Depends(get_db)):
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
def plan_pdf(plan_id: int, db: Session = Depends(get_db)):
    plan = db.get(models.Plan, plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan ne postoji")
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


@app.patch("/klijenti/{klijent_id}", response_model=schemas.KlijentOut)
def izmeni_klijenta(klijent_id: int, podaci: schemas.KlijentUpdate, db: Session = Depends(get_db)):
    klijent = db.get(models.Klijent, klijent_id)
    if klijent is None:
        raise HTTPException(status_code=404, detail="Klijent ne postoji")
    primeni_izmene(klijent, podaci)
    db.commit()
    db.refresh(klijent)
    return klijent


@app.patch("/planovi/{plan_id}", response_model=schemas.PlanOut)
def izmeni_plan(plan_id: int, podaci: schemas.PlanUpdate, db: Session = Depends(get_db)):
    plan = db.get(models.Plan, plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan ne postoji")
    primeni_izmene(plan, podaci)
    db.commit()
    db.refresh(plan)
    return plan


@app.patch("/treninzi/{trening_id}", response_model=schemas.TreningOut)
def izmeni_trening(trening_id: int, podaci: schemas.TreningUpdate, db: Session = Depends(get_db)):
    trening = db.get(models.Trening, trening_id)
    if trening is None:
        raise HTTPException(status_code=404, detail="Trening ne postoji")
    primeni_izmene(trening, podaci)
    db.commit()
    db.refresh(trening)
    return trening


@app.patch("/serije/{serija_id}", response_model=schemas.SerijaOut)
def izmeni_seriju(serija_id: int, podaci: schemas.SerijaUpdate, db: Session = Depends(get_db)):
    serija = db.get(models.SerijaTreninga, serija_id)
    if serija is None:
        raise HTTPException(status_code=404, detail="Serija ne postoji")
    primeni_izmene(serija, podaci)
    db.commit()
    db.refresh(serija)
    return serija


@app.delete("/serije/{serija_id}")
def obrisi_seriju(serija_id: int, db: Session = Depends(get_db)):
    serija = db.get(models.SerijaTreninga, serija_id)
    if serija is None:
        raise HTTPException(status_code=404, detail="Serija ne postoji")
    db.delete(serija)
    db.commit()
    return {"poruka": "Serija obrisana"}


@app.post("/planovi/{plan_id}/kopiraj", response_model=schemas.PlanOut)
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
            db.add(models.VezbaUDanu(
                dan_id=novi_dan.id,
                vezba_id=stavka.vezba_id,
                serije=stavka.serije,
                ponavljanja=stavka.ponavljanja,
            ))

    db.commit()
    db.refresh(novi)
    return novi

@app.patch("/dani/{dan_id}", response_model=schemas.DanOut)
def izmeni_dan(dan_id: int, podaci: schemas.DanUpdate, db: Session = Depends(get_db)):
    dan = db.get(models.DanPlana, dan_id)
    if dan is None:
        raise HTTPException(status_code=404, detail="Dan ne postoji")
    primeni_izmene(dan, podaci)
    db.commit()
    db.refresh(dan)
    return dan


@app.delete("/dani/{dan_id}")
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


@app.patch("/vezbe-u-danu/{stavka_id}", response_model=schemas.VezbaUDanuOut)
def izmeni_vezbu_u_danu(stavka_id: int, podaci: schemas.VezbaUDanuUpdate, db: Session = Depends(get_db)):
    stavka = db.get(models.VezbaUDanu, stavka_id)
    if stavka is None:
        raise HTTPException(status_code=404, detail="Stavka ne postoji")
    primeni_izmene(stavka, podaci)
    db.commit()
    db.refresh(stavka)
    return stavka


@app.delete("/vezbe-u-danu/{stavka_id}")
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


@app.delete("/planovi/{plan_id}")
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


@app.delete("/klijenti/{klijent_id}")
def obrisi_klijenta(klijent_id: int, db: Session = Depends(get_db)):
    klijent = db.get(models.Klijent, klijent_id)
    if klijent is None:
        raise HTTPException(status_code=404, detail="Klijent ne postoji")

    treninzi = db.query(models.Trening).filter(models.Trening.klijent_id == klijent_id).all()
    for trening in treninzi:
        db.query(models.SerijaTreninga).filter(
            models.SerijaTreninga.trening_id == trening.id
        ).delete()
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
def napravi_nalog(podaci: schemas.KorisnikCreate, db: Session = Depends(get_db)):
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


@app.get("/korisnici", response_model=list[schemas.KorisnikOut])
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
    token = napravi_token(korisnik.id, korisnik.uloga)
    return {"access_token": token, "token_type": "bearer"}


@app.get("/ja", response_model=schemas.KorisnikOut)
def ko_sam_ja(korisnik: models.Korisnik = Depends(trenutni_korisnik)):
    return korisnik

app.mount("/app", StaticFiles(directory="frontend", html=True), name="frontend")