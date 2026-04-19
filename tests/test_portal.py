import os
import tempfile

from fastapi.testclient import TestClient

from clinical_rds.portal.app import create_app


def test_portal_home_ok():
    fd, path = tempfile.mkstemp(suffix=".sqlite")
    os.close(fd)
    try:
        url = f"sqlite:///{path}"
        app = create_app(url)
        client = TestClient(app)
        r = client.get("/")
        assert r.status_code == 200
        assert b"Clinical RDS" in r.content
        assert b"0" in r.content  # zero patients/encounters
    finally:
        os.unlink(path)


def test_patient_not_found():
    fd, path = tempfile.mkstemp(suffix=".sqlite")
    os.close(fd)
    try:
        app = create_app(f"sqlite:///{path}")
        client = TestClient(app)
        r = client.get("/patients/999")
        assert r.status_code == 404
    finally:
        os.unlink(path)
