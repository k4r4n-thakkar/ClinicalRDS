import os
import tempfile
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from clinical_rds.storage.schema import EncounterRow, PatientRow, create_engine_from_url, init_db


def test_seed_directory_loads_multiple_patients():
    root = Path(__file__).resolve().parent.parent / "examples" / "adt_samples"
    if not root.is_dir():
        raise AssertionError(f"Missing sample dir: {root}")

    fd, path = tempfile.mkstemp(suffix=".sqlite")
    os.close(fd)
    try:
        url = f"sqlite:///{path}"
        engine = create_engine_from_url(url)
        init_db(engine)

        from clinical_rds.cli import cmd_load_batch
        from argparse import Namespace

        args = Namespace(directory=str(root), glob="*.hl7", database_url=url)
        rc = cmd_load_batch(args)
        assert rc == 0

        with Session(engine) as session:
            np = session.execute(select(PatientRow)).scalars().all()
            ne = session.execute(select(EncounterRow)).scalars().all()
        assert len(np) >= 2
        assert len(ne) >= 6
    finally:
        os.unlink(path)
