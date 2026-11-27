import os
import tempfile

_tmp = tempfile.mkdtemp(prefix="sb-test-")
os.environ.setdefault("SB_DATABASE_URL", f"sqlite:///{_tmp}/test.db")
os.environ["SB_HELP_MIN_SECONDS"] = "30"
os.environ["SB_BCRYPT_ROUNDS"] = "4"  # testlar tez ishlashi uchun

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.core.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import seed  # noqa: E402


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed(db)
    yield


@pytest.fixture
def client():
    return TestClient(app)


def login(client, phone: str, password: str) -> dict:
    r = client.post("/api/auth/login", json={"phone": phone, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def student(client):
    return login(client, "998900000003", "student123")


@pytest.fixture
def teacher(client):
    return login(client, "998900000002", "teacher123")


@pytest.fixture
def admin(client):
    return login(client, "998900000001", "admin123")


@pytest.fixture
def no_wait(monkeypatch):
    """"Topa olmadim" uchun kutish vaqtini o'chiradi."""
    monkeypatch.setattr(get_settings(), "help_min_seconds", 0)
