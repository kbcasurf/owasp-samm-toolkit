"""SQLite data-access layer for the web interview app.

Plain sqlite3 (no ORM): three tables (users, assessments, answers). Schema is
created with CREATE TABLE IF NOT EXISTS, run once at app startup — no
migration framework, since the schema is small and stable.
"""

import datetime
import sqlite3

from .. import assessment, model

ALLOWED_VALUES = assessment.ALLOWED

QUESTION_SEQUENCE = [
    (code, stream) for code in model.practice_codes() for stream in model.STREAMS
]

_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY,
    name          TEXT NOT NULL,
    role          TEXT NOT NULL,
    organization  TEXT NOT NULL,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS assessments (
    id              INTEGER PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id),
    organization    TEXT NOT NULL,
    project         TEXT NOT NULL,
    interviewee     TEXT NOT NULL,
    assessment_date TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'in_progress',
    created_at      TEXT NOT NULL,
    completed_at    TEXT
);

CREATE TABLE IF NOT EXISTS answers (
    assessment_id INTEGER NOT NULL REFERENCES assessments(id),
    practice_code TEXT NOT NULL,
    stream        TEXT NOT NULL,
    level         INTEGER NOT NULL,
    value         REAL NOT NULL,
    PRIMARY KEY (assessment_id, practice_code, stream, level)
);
"""


def get_connection(db_path):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path):
    conn = get_connection(db_path)
    try:
        conn.executescript(_SCHEMA)
        conn.commit()
    finally:
        conn.close()


def _now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def create_user(conn, name, role, organization, email, password_hash):
    cur = conn.execute(
        "INSERT INTO users (name, role, organization, email, password_hash, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (name, role, organization, email, password_hash, _now()),
    )
    conn.commit()
    return cur.lastrowid


def get_user_by_email(conn, email):
    return conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()


def get_user_by_id(conn, user_id):
    return conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def create_assessment(conn, user_id, organization, project, interviewee, assessment_date):
    cur = conn.execute(
        "INSERT INTO assessments "
        "(user_id, organization, project, interviewee, assessment_date, status, created_at) "
        "VALUES (?, ?, ?, ?, ?, 'in_progress', ?)",
        (user_id, organization, project, interviewee, assessment_date, _now()),
    )
    conn.commit()
    return cur.lastrowid


def get_assessment(conn, assessment_id):
    return conn.execute(
        "SELECT * FROM assessments WHERE id = ?", (assessment_id,)
    ).fetchone()


def get_in_progress_assessment(conn, user_id):
    return conn.execute(
        "SELECT * FROM assessments WHERE user_id = ? AND status = 'in_progress' "
        "ORDER BY created_at DESC LIMIT 1",
        (user_id,),
    ).fetchone()


def list_completed_assessments(conn, user_id):
    return conn.execute(
        "SELECT * FROM assessments WHERE user_id = ? AND status = 'completed' "
        "ORDER BY completed_at DESC",
        (user_id,),
    ).fetchall()


def upsert_answer(conn, assessment_id, practice_code, stream, level, value):
    conn.execute(
        "INSERT INTO answers (assessment_id, practice_code, stream, level, value) "
        "VALUES (?, ?, ?, ?, ?) "
        "ON CONFLICT(assessment_id, practice_code, stream, level) "
        "DO UPDATE SET value = excluded.value",
        (assessment_id, practice_code, stream, level, value),
    )
    conn.commit()


def get_answers_for_stream(conn, assessment_id, practice_code, stream):
    rows = conn.execute(
        "SELECT level, value FROM answers "
        "WHERE assessment_id = ? AND practice_code = ? AND stream = ?",
        (assessment_id, practice_code, stream),
    ).fetchall()
    return {row["level"]: row["value"] for row in rows}


def get_all_answers(conn, assessment_id):
    answers = assessment.blank_answers()
    rows = conn.execute(
        "SELECT practice_code, stream, level, value FROM answers WHERE assessment_id = ?",
        (assessment_id,),
    ).fetchall()
    for row in rows:
        answers[row["practice_code"]][row["stream"]][row["level"]] = row["value"]
    return answers


def next_unanswered_step(conn, assessment_id):
    for index, (code, stream) in enumerate(QUESTION_SEQUENCE):
        if len(get_answers_for_stream(conn, assessment_id, code, stream)) < len(model.LEVELS):
            return index
    return None


def mark_completed(conn, assessment_id):
    conn.execute(
        "UPDATE assessments SET status = 'completed', completed_at = ? WHERE id = ?",
        (_now(), assessment_id),
    )
    conn.commit()
