import pytest

from samm_tool.webapp import create_app, db


@pytest.fixture
def conn(tmp_path):
    db_path = str(tmp_path / "test.db")
    db.init_db(db_path)
    connection = db.get_connection(db_path)
    yield connection
    connection.close()


@pytest.fixture
def app(tmp_path):
    return create_app(
        db_path=str(tmp_path / "test.db"), testing=True, instance_path=str(tmp_path)
    )


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def register(client):
    def _register(email="ana@example.com", password="correcthorse", **overrides):
        data = {
            "name": "Ana Tester",
            "role": "AppSec Analyst",
            "organization": "Acme Corp",
            "email": email,
            "password": password,
        }
        data.update(overrides)
        return client.post("/register", data=data)
    return _register


@pytest.fixture
def logged_in_client(client, register):
    register()
    return client
