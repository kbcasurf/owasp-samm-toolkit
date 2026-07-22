import pytest

from samm_tool.webapp import db


@pytest.fixture
def conn(tmp_path):
    db_path = str(tmp_path / "test.db")
    db.init_db(db_path)
    connection = db.get_connection(db_path)
    yield connection
    connection.close()
