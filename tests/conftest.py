import pytest

from app import create_app
from config.db_config import db_init as db
from models.user import User


@pytest.fixture
def client(tmp_path):
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "PROJECT_ROOT": tmp_path,
    })
    with app.app_context():
        db.create_all()
        yield app.test_client()
        db.session.remove()
        db.drop_all()


@pytest.fixture
def user(client):
    row = User(account="12345678901", password="unused")
    db.session.add(row)
    db.session.commit()
    return row
