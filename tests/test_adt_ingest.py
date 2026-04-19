import os
import tempfile

from sqlalchemy.orm import Session

from clinical_rds.hl7.adt_map import map_adt_message
from clinical_rds.hl7.parser import parse_hl7_text
from clinical_rds.storage.repository import ingest_adt_message
from clinical_rds.storage.schema import create_engine_from_url, init_db

SAMPLE_A01 = (
    "MSH|^~\\&|SEND|FAC|REC|FAC|202301011200||ADT^A01|MSG-001|P|2.5\r"
    "PID|1||MRN123^^^MRN||DOE^JOHN||19800101|M\r"
    "PV1|1|I|^ICU|||||||||||||||||VISIT1|||||||||||||||||||||||||202301011100\r"
)


def test_parse_and_map_a01():
    msg = parse_hl7_text(SAMPLE_A01)
    payload = map_adt_message(msg)
    assert payload.metadata.trigger_event == "A01"
    assert payload.metadata.sending_application == "SEND"
    assert payload.metadata.message_control_id == "MSG-001"
    assert payload.patient.primary_id == "MRN123"
    assert payload.patient.family_name == "DOE"
    assert payload.patient.given_name == "JOHN"
    assert payload.encounter.visit_number == "VISIT1"


def test_ingest_idempotent():
    fd, path = tempfile.mkstemp(suffix=".sqlite")
    os.close(fd)
    try:
        url = f"sqlite:///{path}"
        engine = create_engine_from_url(url)
        init_db(engine)

        msg = parse_hl7_text(SAMPLE_A01)
        payload = map_adt_message(msg)

        with Session(engine) as session:
            s1, e1 = ingest_adt_message(session, payload)
            assert s1 == "inserted"
            assert e1 is not None
            session.commit()

        with Session(engine) as session:
            s2, e2 = ingest_adt_message(session, payload)
            assert s2 == "duplicate_control_id"
            assert e2 is None
            session.rollback()
    finally:
        os.unlink(path)
