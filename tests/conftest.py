import pytest
from diary_app.app import app, db, ensure_schema


@pytest.fixture
def client(tmp_path):
    db_path = tmp_path / "test.db"
    app.config["TESTING"] = True
    app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{db_path}"
    app.config["WTF_CSRF_ENABLED"] = False

    with app.app_context():
        ensure_schema()
        yield app.test_client()
        db.session.remove()
        db.drop_all()
