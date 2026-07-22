import sqlite3

import pytest

from samm_tool import assessment as assessment_module
from samm_tool.webapp import db


def _user(conn, email="ana@example.com"):
    return db.create_user(conn, "Ana Tester", "AppSec Analyst", "Acme Corp", email, "hash123")


def _assessment(conn, user_id, organization="TargetOrg"):
    return db.create_assessment(conn, user_id, organization, "ProjX", "Bob", "2026-07-22")


def test_init_db_is_idempotent(tmp_path):
    db_path = str(tmp_path / "test.db")
    db.init_db(db_path)
    db.init_db(db_path)  # must not raise
    connection = db.get_connection(db_path)
    tables = {row["name"] for row in connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    )}
    connection.close()
    assert {"users", "assessments", "answers"} <= tables


def test_create_and_get_user(conn):
    user_id = _user(conn)
    row = db.get_user_by_id(conn, user_id)
    assert row["email"] == "ana@example.com"
    assert db.get_user_by_email(conn, "ana@example.com")["id"] == user_id
    assert db.get_user_by_email(conn, "missing@example.com") is None


def test_duplicate_email_rejected(conn):
    _user(conn)
    with pytest.raises(sqlite3.IntegrityError):
        _user(conn)


def test_progress_starts_at_step_zero(conn):
    aid = _assessment(conn, _user(conn))
    assert db.next_unanswered_step(conn, aid) == 0


def test_upsert_advances_progress_to_next_pair(conn):
    aid = _assessment(conn, _user(conn))
    for level in (1, 2, 3):
        db.upsert_answer(conn, aid, "SM", "A", level, 1.0)
    # SM/A is QUESTION_SEQUENCE[0]; SM/B is QUESTION_SEQUENCE[1]
    assert db.QUESTION_SEQUENCE[0] == ("SM", "A")
    assert db.next_unanswered_step(conn, aid) == 1


def test_upsert_overwrites_existing_value(conn):
    aid = _assessment(conn, _user(conn))
    db.upsert_answer(conn, aid, "SM", "A", 1, 0.25)
    db.upsert_answer(conn, aid, "SM", "A", 1, 1.0)
    assert db.get_answers_for_stream(conn, aid, "SM", "A") == {1: 1.0}


def test_next_unanswered_step_is_none_once_all_answered(conn):
    aid = _assessment(conn, _user(conn))
    for code, stream in db.QUESTION_SEQUENCE:
        for level in (1, 2, 3):
            db.upsert_answer(conn, aid, code, stream, level, 1.0)
    assert db.next_unanswered_step(conn, aid) is None


def test_get_all_answers_matches_blank_answers_shape_and_defaults_to_zero(conn):
    aid = _assessment(conn, _user(conn))
    db.upsert_answer(conn, aid, "SM", "A", 1, 1.0)
    answers = db.get_all_answers(conn, aid)
    assessment_module._validate(answers)  # raises if shape/values are wrong
    assert answers["SM"]["A"][1] == 1.0
    assert answers["SM"]["A"][2] == 0.0
    assert answers["OM"]["B"][3] == 0.0


def test_mark_completed_sets_status_and_timestamp(conn):
    aid = _assessment(conn, _user(conn))
    assert db.get_assessment(conn, aid)["status"] == "in_progress"
    db.mark_completed(conn, aid)
    row = db.get_assessment(conn, aid)
    assert row["status"] == "completed"
    assert row["completed_at"] is not None


def test_list_completed_and_get_in_progress(conn):
    user_id = _user(conn)
    aid1 = _assessment(conn, user_id, organization="Org1")
    aid2 = _assessment(conn, user_id, organization="Org2")
    db.mark_completed(conn, aid1)
    completed_ids = [row["id"] for row in db.list_completed_assessments(conn, user_id)]
    assert completed_ids == [aid1]
    assert db.get_in_progress_assessment(conn, user_id)["id"] == aid2
