import pytest
from app import create_app
from models import db

@pytest.fixture()
def app(tmp_path):
    database = tmp_path / "test.db"
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{database.as_posix()}",
        "JWT_SECRET_KEY": "test-secret",
        "SECRET_KEY": "test-secret",
        "CREATE_ADMIN": False
    })
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture()
def client(app):
    return app.test_client()

@pytest.fixture()
def auth_headers(client):
    client.post("/api/auth/register", json={
        "username": "tester", "email": "test@example.com", "password": "password123"
    })
    response = client.post("/api/auth/login", json={
        "email": "test@example.com", "password": "password123"
    })
    return {"Authorization": f"Bearer {response.json['access_token']}"}
