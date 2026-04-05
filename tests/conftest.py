import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.dependencies import get_db
from app.database import Base
from app.main import app
from app.models.user import User

SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///:memory:"

test_engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine,
)


def _override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def override_get_db():
    Base.metadata.create_all(bind=test_engine)
    app.dependency_overrides[get_db] = _override_get_db
    yield
    app.dependency_overrides.pop(get_db, None)
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def client(override_get_db):
    with TestClient(app) as test_client:
        yield test_client


_AUTH_USER_PAYLOAD = {
    "email": "records_user@example.com",
    "password": "strongpassword123",
    "role": "viewer",
}


@pytest.fixture
def authorized_client(client):
    reg = client.post("/users/", json=_AUTH_USER_PAYLOAD)
    assert reg.status_code == 200
    user_id = reg.json()["id"]

    db = TestingSessionLocal()
    try:
        # Records routes require admin (writes) or analyst/admin (list); registration is viewer-only.
        user = db.query(User).filter(User.id == user_id).one()
        user.role = "admin"
        db.commit()
    finally:
        db.close()

    login_resp = client.post(
        "/login",
        data={
            "username": _AUTH_USER_PAYLOAD["email"],
            "password": _AUTH_USER_PAYLOAD["password"],
        },
    )
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]
    client.headers.update({"Authorization": f"Bearer {token}"})
    return client
