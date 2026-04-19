from __future__ import annotations

from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from clinical_rds.storage.schema import EncounterRow, PatientRow, create_engine_from_url, init_db

_TEMPLATES = Jinja2Templates(directory=str(Path(__file__).resolve().parent / "templates"))


def get_session(request: Request):
    engine = request.app.state.engine
    with Session(engine) as session:
        yield session


def create_app(database_url: str) -> FastAPI:
    engine = create_engine_from_url(database_url)
    init_db(engine)

    app = FastAPI(title="Clinical RDS Portal", docs_url=None, redoc_url=None)
    app.state.engine = engine

    @app.get("/", response_class=HTMLResponse)
    def home(request: Request, session: Session = Depends(get_session)):
        np = session.execute(select(PatientRow)).scalars().all()
        ne = session.execute(select(EncounterRow)).scalars().all()
        return _TEMPLATES.TemplateResponse(
            request,
            "home.html",
            {
                "title": "Clinical RDS",
                "patient_count": len(np),
                "encounter_count": len(ne),
            },
        )

    @app.get("/patients", response_class=HTMLResponse)
    def patients(request: Request, session: Session = Depends(get_session)):
        rows = (
            session.execute(select(PatientRow).order_by(PatientRow.id.desc()))
            .scalars()
            .all()
        )
        return _TEMPLATES.TemplateResponse(
            request,
            "patients.html",
            {"title": "Patients", "patients": rows},
        )

    @app.get("/patients/{patient_id}", response_class=HTMLResponse)
    def patient_detail(
        request: Request,
        patient_id: int,
        session: Session = Depends(get_session),
    ):
        stmt = (
            select(PatientRow)
            .where(PatientRow.id == patient_id)
            .options(joinedload(PatientRow.encounters))
        )
        patient = session.execute(stmt).scalar_one_or_none()
        if patient is None:
            return HTMLResponse("Patient not found", status_code=404)
        encs = sorted(patient.encounters, key=lambda e: e.id, reverse=True)
        return _TEMPLATES.TemplateResponse(
            request,
            "patient_detail.html",
            {"title": f"Patient {patient.primary_id}", "patient": patient, "encounters": encs},
        )

    @app.get("/encounters", response_class=HTMLResponse)
    def encounters(request: Request, session: Session = Depends(get_session)):
        rows = (
            session.execute(
                select(EncounterRow)
                .options(joinedload(EncounterRow.patient))
                .order_by(EncounterRow.id.desc())
            )
            .scalars()
            .unique()
            .all()
        )
        return _TEMPLATES.TemplateResponse(
            request,
            "encounters.html",
            {"title": "Encounters", "encounters": rows},
        )

    return app
