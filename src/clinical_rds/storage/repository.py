from __future__ import annotations

from typing import Optional, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from clinical_rds.models.canonical import AdtCanonicalMessage
from clinical_rds.storage.schema import EncounterRow, PatientRow


def _merge_patient_demographics(existing: PatientRow, payload: AdtCanonicalMessage) -> None:
    """Last-writer-wins for non-empty fields (typical for A08 / demographic updates)."""
    p = payload.patient
    for attr in (
        "identifier_type_code",
        "family_name",
        "given_name",
        "birth_date",
        "administrative_sex",
    ):
        val = getattr(p, attr)
        if val not in (None, ""):
            setattr(existing, attr, val)


def _find_or_create_patient(session: Session, payload: AdtCanonicalMessage) -> PatientRow:
    p = payload.patient
    stmt = select(PatientRow).where(
        PatientRow.primary_id == p.primary_id,
        PatientRow.assigning_authority == p.assigning_authority,
    )
    existing = session.scalars(stmt).first()
    if existing:
        _merge_patient_demographics(existing, payload)
        return existing

    row = PatientRow(
        primary_id=p.primary_id,
        assigning_authority=p.assigning_authority,
        identifier_type_code=p.identifier_type_code,
        family_name=p.family_name,
        given_name=p.given_name,
        birth_date=p.birth_date,
        administrative_sex=p.administrative_sex,
    )
    session.add(row)
    session.flush()
    return row


def ingest_adt_message(session: Session, payload: AdtCanonicalMessage) -> Tuple[str, Optional[int]]:
    """
    Persist one ADT message. Returns (status, encounter_id) where status is
    'inserted' or 'duplicate_control_id'.
    """
    m = payload.metadata
    stmt = select(EncounterRow).where(EncounterRow.message_control_id == m.message_control_id)
    if session.scalars(stmt).first():
        return "duplicate_control_id", None

    patient = _find_or_create_patient(session, payload)
    enc = EncounterRow(
        patient_id=patient.id,
        message_control_id=m.message_control_id,
        trigger_event=m.trigger_event,
        message_type=m.message_type,
        message_datetime=m.message_datetime,
        sending_application=m.sending_application,
        sending_facility=m.sending_facility,
        receiving_application=m.receiving_application,
        receiving_facility=m.receiving_facility,
        hl7_version=m.hl7_version,
        visit_number=payload.encounter.visit_number,
        patient_class=payload.encounter.patient_class,
        assigned_location=payload.encounter.assigned_location,
        attending_physician=payload.encounter.attending_physician,
        admit_datetime=payload.encounter.admit_datetime,
        discharge_datetime=payload.encounter.discharge_datetime,
        event_recorded_datetime=payload.encounter.event_recorded_datetime,
        raw_payload_sha256=payload.raw_payload_sha256,
    )
    session.add(enc)
    session.flush()
    return "inserted", enc.id
