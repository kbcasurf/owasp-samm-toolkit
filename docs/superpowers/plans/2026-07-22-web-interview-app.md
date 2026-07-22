# Web Interview App Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace manual `assessment.yaml` editing with a local Flask web app (login, register, one-question-at-a-time interview, results) backed by SQLite, while keeping the existing YAML/CLI workflow fully working.

**Architecture:** A new `samm_tool/webapp/` package (Flask app factory + blueprints + Jinja2 templates) sits alongside the existing pure-Python modules (`model`, `assessment`, `scoring`, `roadmap`, `report`, `radar`) and reuses them unmodified. The web app builds the same `answers` dict shape those modules already expect, but sources it from SQLite (via a stdlib-`sqlite3` data-access layer, `db.py`) instead of from `assessment.yaml`.

**Tech Stack:** Flask (new optional dependency, extra `web`), Jinja2 (ships with Flask), `sqlite3` (stdlib, no ORM), `werkzeug.security` for password hashing (ships with Flask). No JS framework — server-rendered HTML forms, plain CSS.

**Reference spec:** `docs/superpowers/specs/2026-07-22-web-interview-app-design.md`

## Global Constraints

- The existing YAML/CLI path (`samm-tool init/score/roadmap/report`) must keep working unmodified, and must NOT require Flask to be installed — only `samm-tool web` needs it. Any import of Flask/webapp code from `cli.py` must be a lazy, in-function import.
- No ORM — use `sqlite3` directly with parameterized queries (never string-format SQL).
- Passwords: hashed with `werkzeug.security.generate_password_hash` / `check_password_hash`, minimum 8 characters, no other complexity rules.
- Sessions: Flask's signed-cookie session; `SECRET_KEY` generated once and persisted at `<instance_path>/secret_key`.
- CSRF: hand-rolled per-session token, no Flask-WTF dependency.
- Every route under `/assessments/<id>/...` must verify the assessment belongs to the logged-in user (404 otherwise).
- User-supplied free text (organization, project, interviewee, name, role) must only ever reach HTML via Jinja2 auto-escaped variable interpolation — never via `| safe` or raw string concatenation. The SVG radar (`radar.render()`) contains no user input, so it alone may be marked `| safe`.
- Line length ≤ 100 chars (repo's `ruff` config: `line-length = 100`, `target-version = "py39"`). Run `ruff check .` before considering any task done.
- Answer values are always one of `{0.0, 0.25, 0.5, 0.75, 1.0}` (`samm_tool.assessment.ALLOWED`).
- The 30-question sequence is the canonical order `model.practice_codes() × model.STREAMS` (15 practices × 2 streams A/B), fixed and never reordered.

---

## Task 1: SQLite data-access layer (`db.py`)

**Files:**
- Create: `samm_tool/webapp/__init__.py` (empty file for now — package marker only; `create_app` is added in Task 2)
- Create: `samm_tool/webapp/db.py`
- Test: `tests/webapp/conftest.py`
- Test: `tests/webapp/test_db.py`

**Interfaces:**
- Consumes: `samm_tool.model.practice_codes()`, `samm_tool.model.STREAMS`, `samm_tool.model.LEVELS`, `samm_tool.assessment.blank_answers()`, `samm_tool.assessment.ALLOWED`, `samm_tool.assessment._validate(answers)`.
- Produces (used by every later task):
  - `db.QUESTION_SEQUENCE: list[tuple[str, str]]` — 30 `(practice_code, stream)` pairs in canonical order.
  - `db.ALLOWED_VALUES: set[float]`
  - `db.get_connection(db_path: str) -> sqlite3.Connection` (row_factory = `sqlite3.Row`)
  - `db.init_db(db_path: str) -> None`
  - `db.create_user(conn, name, role, organization, email, password_hash) -> int` (raises `sqlite3.IntegrityError` on duplicate email)
  - `db.get_user_by_email(conn, email) -> sqlite3.Row | None`
  - `db.get_user_by_id(conn, user_id) -> sqlite3.Row | None`
  - `db.create_assessment(conn, user_id, organization, project, interviewee, assessment_date) -> int`
  - `db.get_assessment(conn, assessment_id) -> sqlite3.Row | None`
  - `db.get_in_progress_assessment(conn, user_id) -> sqlite3.Row | None`
  - `db.list_completed_assessments(conn, user_id) -> list[sqlite3.Row]`
  - `db.upsert_answer(conn, assessment_id, practice_code, stream, level, value) -> None`
  - `db.get_answers_for_stream(conn, assessment_id, practice_code, stream) -> dict[int, float]`
  - `db.get_all_answers(conn, assessment_id) -> dict` (same shape as `assessment.blank_answers()`)
  - `db.next_unanswered_step(conn, assessment_id) -> int | None`
  - `db.mark_completed(conn, assessment_id) -> None`

- [ ] **Step 1: Create the package marker**

Create `samm_tool/webapp/__init__.py` with just:

```python
"""Local Flask web app: login, interview, and results for OWASP SAMM assessments."""
```

- [ ] **Step 2: Write the failing tests for the data-access layer**

Create `tests/webapp/conftest.py`:

```python
import pytest

from samm_tool.webapp import db


@pytest.fixture
def conn(tmp_path):
    db_path = str(tmp_path / "test.db")
    db.init_db(db_path)
    connection = db.get_connection(db_path)
    yield connection
    connection.close()
```

Create `tests/webapp/test_db.py`:

```python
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
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `pytest tests/webapp/test_db.py -v`
Expected: FAIL/ERROR — `ModuleNotFoundError: No module named 'samm_tool.webapp.db'` (module doesn't exist yet).

- [ ] **Step 4: Implement `samm_tool/webapp/db.py`**

```python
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
    return datetime.datetime.utcnow().isoformat()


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
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `pytest tests/webapp/test_db.py -v`
Expected: all tests PASS.

- [ ] **Step 6: Commit**

```bash
git add samm_tool/webapp/__init__.py samm_tool/webapp/db.py tests/webapp/conftest.py tests/webapp/test_db.py
git commit -m "$(cat <<'EOF'
Add SQLite data-access layer for the web interview app

Plain sqlite3 (no ORM), matching the toolkit's dependency-free style.
Progress through the 30-question sequence is derived from which
(practice, stream) pairs already have saved answers, so there's no
separate "current step" column to keep in sync.
EOF
)"
```

---

## Task 2: Flask app skeleton + authentication

**Files:**
- Modify: `samm_tool/webapp/__init__.py` (add `create_app`)
- Create: `samm_tool/webapp/auth.py`
- Create: `samm_tool/webapp/templates/base.html`
- Create: `samm_tool/webapp/templates/login.html`
- Create: `samm_tool/webapp/templates/register.html`
- Create: `samm_tool/webapp/static/.gitkeep` (placeholder so the empty `static/` dir is tracked until Task 6 adds `style.css`)
- Modify: `samm_tool/cli.py` (add `web` subcommand)
- Modify: `pyproject.toml` (Flask dependency, package list, package-data)
- Modify: `.gitignore` (ignore `/instance/`)
- Test: `tests/webapp/conftest.py` (add `app`/`client` fixtures)
- Test: `tests/webapp/test_auth.py`
- Test: `tests/webapp/test_cli_web.py`

**Interfaces:**
- Consumes: `db.get_connection`, `db.init_db`, `db.create_user`, `db.get_user_by_email`, `db.get_user_by_id` from Task 1.
- Produces (used by every later task):
  - `webapp.create_app(db_path=None, testing=False, instance_path=None) -> flask.Flask` (tests must always pass `instance_path=str(tmp_path)` so nothing is ever written outside the test sandbox)
  - `auth.bp` (Blueprint, registered at app root: `/register`, `/login`, `/logout`)
  - `auth.hash_password(password: str) -> str`
  - `auth.verify_password(password_hash: str, password: str) -> bool`
  - `auth.login_required(view) -> view` (decorator; redirects to `/login?next=...` when `session["user_id"]` is missing)
  - `auth.generate_csrf_token() -> str` (registered as the Jinja global `csrf_token()`)
  - `auth.validate_csrf(token: str | None) -> bool` (always `True` when `app.config["CSRF_ENABLED"]` is `False`)
  - `app.config["DATABASE"]` — path to the SQLite file used by every route.
  - CLI: `samm-tool web [--host HOST] [--port PORT] [--debug]`

- [ ] **Step 1: Add Flask as an optional dependency and register the new subpackage**

Read `pyproject.toml` first (already read above), then edit it:

```toml
[project.optional-dependencies]
dev = ["pytest>=7", "ruff>=0.5", "Flask>=3.0"]
web = ["Flask>=3.0"]

[tool.setuptools]
packages = ["samm_tool", "samm_tool.webapp"]

[tool.setuptools.package-data]
"samm_tool.webapp" = ["templates/*.html", "static/*.css"]
```

(Keep every other existing key in `pyproject.toml` unchanged — only these blocks change/are added.)

- [ ] **Step 2: Ignore local instance data**

Add to `.gitignore`:

```
# Web app local instance data (SQLite DB, secret key) — never commit
/instance/
```

- [ ] **Step 3: Install Flask locally so the tests in this task can run**

Run: `pip install -e ".[dev]"`
Expected: Flask installs successfully alongside pytest/ruff.

- [ ] **Step 4: Write the failing tests for auth**

Extend `tests/webapp/conftest.py` (append to the file from Task 1, keep the existing `conn` fixture):

```python
from samm_tool.webapp import create_app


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
```

Create `tests/webapp/test_auth.py`:

```python
from samm_tool.webapp import create_app
from samm_tool.webapp.auth import login_required


def test_register_creates_user_and_logs_in(client, register):
    response = register()
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")
    with client.session_transaction() as sess:
        assert sess["user_id"] is not None


def test_register_rejects_short_password(client, register):
    response = register(password="short")
    assert response.status_code == 200  # re-renders the form with an error
    with client.session_transaction() as sess:
        assert "user_id" not in sess


def test_register_rejects_duplicate_email(client, register):
    register(email="dup@example.com")
    with client.session_transaction() as sess:
        sess.clear()
    response = register(email="dup@example.com", name="Outra Ana")
    assert response.status_code == 200
    assert "cadastrado".encode("utf-8") in response.data


def test_login_success_redirects_to_dashboard(client, register):
    register(email="login@example.com")
    with client.session_transaction() as sess:
        sess.clear()
    response = client.post(
        "/login", data={"email": "login@example.com", "password": "correcthorse"}
    )
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")
    with client.session_transaction() as sess:
        assert sess["user_id"] is not None


def test_login_wrong_password_fails(client, register):
    register(email="wrong@example.com")
    with client.session_transaction() as sess:
        sess.clear()
    response = client.post(
        "/login", data={"email": "wrong@example.com", "password": "nope"}
    )
    assert response.status_code == 200
    with client.session_transaction() as sess:
        assert "user_id" not in sess


def test_logout_clears_session(logged_in_client):
    response = logged_in_client.post("/logout")
    assert response.status_code == 302
    with logged_in_client.session_transaction() as sess:
        assert "user_id" not in sess


def test_login_required_redirects_anonymous_user():
    from flask import Flask

    probe = Flask(__name__)
    probe.secret_key = "test"

    @probe.route("/protected")
    @login_required
    def protected():
        return "secret"

    response = probe.test_client().get("/protected")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_csrf_is_enforced_outside_testing_mode(tmp_path):
    app = create_app(
        db_path=str(tmp_path / "csrf.db"), testing=False, instance_path=str(tmp_path)
    )
    response = app.test_client().post(
        "/register",
        data={
            "name": "Ana",
            "role": "Analyst",
            "organization": "Acme",
            "email": "csrf@example.com",
            "password": "correcthorse",
            # no csrf_token field
        },
    )
    assert response.status_code == 400
```

Create `tests/webapp/test_cli_web.py`:

```python
from samm_tool import cli


class _DummyApp:
    def __init__(self):
        self.run_kwargs = None

    def run(self, **kwargs):
        self.run_kwargs = kwargs


def test_web_command_creates_and_runs_the_app(monkeypatch):
    dummy = _DummyApp()
    monkeypatch.setattr("samm_tool.webapp.create_app", lambda **kwargs: dummy)

    parser = cli.build_parser()
    args = parser.parse_args(["web", "--host", "0.0.0.0", "--port", "8080"])
    args.func(args)

    assert dummy.run_kwargs == {"host": "0.0.0.0", "port": 8080, "debug": False}
```

- [ ] **Step 5: Run the tests to verify they fail**

Run: `pytest tests/webapp/test_auth.py tests/webapp/test_cli_web.py -v`
Expected: FAIL/ERROR — `create_app` doesn't exist yet, and `web` isn't a valid subcommand.

- [ ] **Step 6: Implement `samm_tool/webapp/auth.py`**

```python
"""Registration, login, logout, CSRF, and the login_required decorator."""

import functools
import secrets
import sqlite3

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from . import db as webapp_db

bp = Blueprint("auth", __name__)

MIN_PASSWORD_LENGTH = 8


def hash_password(password):
    return generate_password_hash(password)


def verify_password(password_hash, password):
    return check_password_hash(password_hash, password)


def generate_csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)
    return session["csrf_token"]


def validate_csrf(token):
    if not current_app.config.get("CSRF_ENABLED", True):
        return True
    expected = session.get("csrf_token")
    return bool(expected) and bool(token) and secrets.compare_digest(expected, token)


def login_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("user_id") is None:
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def _conn():
    return webapp_db.get_connection(current_app.config["DATABASE"])


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        if not validate_csrf(request.form.get("csrf_token")):
            return "Invalid CSRF token", 400

        name = request.form.get("name", "").strip()
        role = request.form.get("role", "").strip()
        organization = request.form.get("organization", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        error = None
        if not all([name, role, organization, email, password]):
            error = "Preencha todos os campos."
        elif len(password) < MIN_PASSWORD_LENGTH:
            error = f"A senha deve ter ao menos {MIN_PASSWORD_LENGTH} caracteres."

        if error is None:
            conn = _conn()
            try:
                user_id = webapp_db.create_user(
                    conn, name, role, organization, email, hash_password(password)
                )
            except sqlite3.IntegrityError:
                error = f"O e-mail {email} já está cadastrado."
            else:
                session.clear()
                session["user_id"] = user_id
                return redirect("/")
            finally:
                conn.close()

        flash(error)

    return render_template("register.html")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if not validate_csrf(request.form.get("csrf_token")):
            return "Invalid CSRF token", 400

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = _conn()
        try:
            user = webapp_db.get_user_by_email(conn, email)
        finally:
            conn.close()

        if user is None or not verify_password(user["password_hash"], password):
            flash("E-mail ou senha inválidos.")
        else:
            session.clear()
            session["user_id"] = user["id"]
            return redirect(request.args.get("next") or "/")

    return render_template("login.html")


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
```

- [ ] **Step 7: Create the shared templates**

Create `samm_tool/webapp/templates/base.html`:

```html
<!doctype html>
<html lang="pt-br">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{% block title %}OWASP SAMM Toolkit{% endblock %}</title>
  <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
</head>
<body>
  <header class="topbar">
    <span class="brand">OWASP SAMM Toolkit</span>
    {% if session.get('user_id') %}
    <nav>
      <a href="/">Minhas avaliações</a>
      <form action="{{ url_for('auth.logout') }}" method="post" class="inline-form">
        <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
        <button type="submit" class="link-button">Sair</button>
      </form>
    </nav>
    {% endif %}
  </header>
  <main class="container">
    {% for message in get_flashed_messages() %}
      <p class="flash">{{ message }}</p>
    {% endfor %}
    {% block content %}{% endblock %}
  </main>
</body>
</html>
```

Create `samm_tool/webapp/templates/login.html`:

```html
{% extends "base.html" %}
{% block title %}Entrar{% endblock %}
{% block content %}
<h1>Entrar</h1>
<form method="post" class="card">
  <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
  <label>E-mail<input type="email" name="email" required autofocus></label>
  <label>Senha<input type="password" name="password" required></label>
  <button type="submit" class="button primary">Entrar</button>
</form>
<p>Não tem conta? <a href="{{ url_for('auth.register') }}">Cadastre-se</a></p>
{% endblock %}
```

Create `samm_tool/webapp/templates/register.html`:

```html
{% extends "base.html" %}
{% block title %}Cadastro{% endblock %}
{% block content %}
<h1>Cadastro</h1>
<form method="post" class="card">
  <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
  <label>Nome<input type="text" name="name" required autofocus></label>
  <label>Cargo<input type="text" name="role" required></label>
  <label>Organização<input type="text" name="organization" required></label>
  <label>E-mail<input type="email" name="email" required></label>
  <label>Senha (mínimo 8 caracteres)<input type="password" name="password" minlength="8" required></label>
  <button type="submit" class="button primary">Cadastrar</button>
</form>
<p>Já tem conta? <a href="{{ url_for('auth.login') }}">Entrar</a></p>
{% endblock %}
```

Create an empty placeholder so git tracks the directory before Task 6 adds real CSS: `samm_tool/webapp/static/.gitkeep` (empty file).

- [ ] **Step 8: Implement `create_app` in `samm_tool/webapp/__init__.py`**

Replace the file's contents with:

```python
"""Local Flask web app: login, interview, and results for OWASP SAMM assessments."""

import os

from flask import Flask

from . import auth, db


def _load_or_create_secret_key(instance_path):
    key_path = os.path.join(instance_path, "secret_key")
    if os.path.exists(key_path):
        with open(key_path, encoding="utf-8") as fh:
            return fh.read().strip()
    key = os.urandom(32).hex()
    with open(key_path, "w", encoding="utf-8") as fh:
        fh.write(key)
    return key


def create_app(db_path=None, testing=False, instance_path=None):
    app = Flask(__name__, instance_relative_config=True, instance_path=instance_path)
    os.makedirs(app.instance_path, exist_ok=True)

    app.config["DATABASE"] = db_path or os.path.join(app.instance_path, "samm.db")
    app.config["TESTING"] = testing
    app.config["CSRF_ENABLED"] = not testing
    app.secret_key = (
        "test-secret-key" if testing else _load_or_create_secret_key(app.instance_path)
    )

    db.init_db(app.config["DATABASE"])

    app.jinja_env.globals["csrf_token"] = auth.generate_csrf_token

    app.register_blueprint(auth.bp)

    return app
```

- [ ] **Step 9: Wire the `web` subcommand into the CLI**

Modify `samm_tool/cli.py`. Add this function near the other `_cmd_*` functions (after `_cmd_report`):

```python
def _cmd_web(args):
    from .webapp import create_app  # lazy: keep Flask optional for the YAML/CLI path

    app = create_app()
    app.run(host=args.host, port=args.port, debug=args.debug)
```

In `build_parser()`, add this block right before the `return parser` line:

```python
    p_web = sub.add_parser("web", help="run the local web interview app")
    p_web.add_argument("--host", default="127.0.0.1")
    p_web.add_argument("--port", type=int, default=5000)
    p_web.add_argument("--debug", action="store_true")
    p_web.set_defaults(func=_cmd_web)
```

- [ ] **Step 10: Run the tests to verify they pass**

Run: `pytest tests/webapp/ -v`
Expected: all tests PASS (Task 1's `test_db.py` and Task 2's `test_auth.py`/`test_cli_web.py`).

- [ ] **Step 11: Lint**

Run: `ruff check .`
Expected: no errors. Fix any line-length or unused-import issues before continuing.

- [ ] **Step 12: Commit**

```bash
git add samm_tool/webapp/__init__.py samm_tool/webapp/auth.py \
        samm_tool/webapp/templates/base.html samm_tool/webapp/templates/login.html \
        samm_tool/webapp/templates/register.html samm_tool/webapp/static/.gitkeep \
        samm_tool/cli.py pyproject.toml .gitignore \
        tests/webapp/conftest.py tests/webapp/test_auth.py tests/webapp/test_cli_web.py
git commit -m "$(cat <<'EOF'
Add Flask app skeleton with login/register/logout

Flask is an optional 'web' extra so the YAML/CLI path stays
dependency-free; samm-tool gains a `web` subcommand. Auth uses
werkzeug's PBKDF2 password hashing, a persisted random SECRET_KEY,
and a hand-rolled per-session CSRF token (no Flask-WTF needed).
EOF
)"
```

---

## Task 3: Questionnaire flow and results page

**Files:**
- Create: `samm_tool/webapp/interview.py`
- Create: `samm_tool/webapp/templates/questionnaire.html`
- Create: `samm_tool/webapp/templates/result.html`
- Modify: `samm_tool/webapp/__init__.py` (register `interview.bp`)
- Test: `tests/webapp/test_questionnaire_and_result.py`

**Interfaces:**
- Consumes: everything from `db.py` (Task 1) and `auth.login_required` / `auth.validate_csrf` (Task 2); `samm_tool.model`, `samm_tool.scoring`, `samm_tool.roadmap`, `samm_tool.radar`, `samm_tool.report` (unmodified).
- Produces (used by Tasks 4 and 5):
  - `interview.bp` (Blueprint)
  - Routes: `GET/POST /assessments/<int:assessment_id>/questionnaire`, `GET /assessments/<int:assessment_id>/result`, `GET /assessments/<int:assessment_id>/download/<string:kind>`
  - `interview._conn()` and `interview._owned_assessment_or_404(conn, assessment_id)` helpers (used again in Tasks 4/5).

- [ ] **Step 1: Write the failing tests**

Create `tests/webapp/test_questionnaire_and_result.py`:

```python
from samm_tool.webapp import db


def _new_assessment(app, user_email="ana@example.com"):
    conn = db.get_connection(app.config["DATABASE"])
    user = db.get_user_by_email(conn, user_email)
    aid = db.create_assessment(conn, user["id"], "TargetOrg", "ProjX", "Bob", "2026-07-22")
    conn.close()
    return aid


def test_anonymous_user_is_redirected_to_login(client):
    response = client.get("/assessments/1/questionnaire")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_questionnaire_shows_first_question_by_default(app, logged_in_client):
    aid = _new_assessment(app)
    response = logged_in_client.get(f"/assessments/{aid}/questionnaire")
    assert response.status_code == 200
    assert b"SM" in response.data
    assert "Pergunta 1 de 30".encode("utf-8") in response.data


def test_answering_advances_to_next_step(app, logged_in_client):
    aid = _new_assessment(app)
    response = logged_in_client.post(
        f"/assessments/{aid}/questionnaire",
        data={
            "csrf_token": "ignored-in-testing-mode",
            "step": "0",
            "level_1": "1.0",
            "level_2": "0.5",
            "level_3": "0.0",
        },
    )
    assert response.status_code == 302
    assert response.headers["Location"].endswith(
        f"/assessments/{aid}/questionnaire?step=1"
    )
    conn = db.get_connection(app.config["DATABASE"])
    assert db.get_answers_for_stream(conn, aid, "SM", "A") == {1: 1.0, 2: 0.5, 3: 0.0}
    conn.close()


def test_invalid_answer_value_is_rejected_without_saving(app, logged_in_client):
    aid = _new_assessment(app)
    response = logged_in_client.post(
        f"/assessments/{aid}/questionnaire",
        data={"csrf_token": "x", "step": "0", "level_1": "0.9", "level_2": "0.0", "level_3": "0.0"},
    )
    assert response.status_code == 200
    conn = db.get_connection(app.config["DATABASE"])
    assert db.get_answers_for_stream(conn, aid, "SM", "A") == {}
    conn.close()


def test_other_users_assessment_is_not_accessible(app, client, register):
    register(email="owner@example.com")
    aid = _new_assessment(app, user_email="owner@example.com")
    with client.session_transaction() as sess:
        sess.clear()
    register(email="intruder@example.com")
    response = client.get(f"/assessments/{aid}/questionnaire")
    assert response.status_code == 404


def _answer_all_steps(client, app, aid):
    for step, (code, stream) in enumerate(db.QUESTION_SEQUENCE):
        response = client.post(
            f"/assessments/{aid}/questionnaire",
            data={
                "csrf_token": "x", "step": str(step),
                "level_1": "1.0", "level_2": "1.0", "level_3": "1.0",
            },
        )
    return response


def test_completing_last_step_marks_completed_and_redirects_to_result(app, logged_in_client):
    aid = _new_assessment(app)
    response = _answer_all_steps(logged_in_client, app, aid)
    assert response.status_code == 302
    assert response.headers["Location"].endswith(f"/assessments/{aid}/result")
    conn = db.get_connection(app.config["DATABASE"])
    assert db.get_assessment(conn, aid)["status"] == "completed"
    conn.close()


def test_result_redirects_back_to_questionnaire_when_incomplete(app, logged_in_client):
    aid = _new_assessment(app)
    response = logged_in_client.get(f"/assessments/{aid}/result")
    assert response.status_code == 302
    assert "questionnaire" in response.headers["Location"]


def test_result_shows_scores_and_escapes_user_input(app, logged_in_client):
    aid = _new_assessment(app)
    _answer_all_steps(logged_in_client, app, aid)
    conn = db.get_connection(app.config["DATABASE"])
    conn.execute(
        "UPDATE assessments SET organization = ? WHERE id = ?",
        ("<script>alert(1)</script>", aid),
    )
    conn.commit()
    conn.close()

    response = logged_in_client.get(f"/assessments/{aid}/result")
    assert response.status_code == 200
    assert b"3.00" in response.data  # every level answered 1.0 -> overall score 3.00
    assert b"<script>alert(1)</script>" not in response.data
    assert b"&lt;script&gt;" in response.data


def test_downloadable_report_and_radar_are_generated(app, logged_in_client):
    aid = _new_assessment(app)
    _answer_all_steps(logged_in_client, app, aid)
    logged_in_client.get(f"/assessments/{aid}/result")

    report_response = logged_in_client.get(f"/assessments/{aid}/download/report.md")
    assert report_response.status_code == 200
    assert b"OWASP SAMM" in report_response.data

    radar_response = logged_in_client.get(f"/assessments/{aid}/download/radar.svg")
    assert radar_response.status_code == 200
    assert b"<svg" in radar_response.data
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `pytest tests/webapp/test_questionnaire_and_result.py -v`
Expected: FAIL/ERROR — `samm_tool.webapp.interview` doesn't exist and the routes 404.

- [ ] **Step 3: Implement `samm_tool/webapp/interview.py`**

```python
"""Routes for the interview flow: questionnaire, results, downloads."""

import os

from flask import Blueprint, abort, current_app, redirect, render_template, request, send_file
from flask import session, url_for

from . import db as webapp_db
from .auth import login_required, validate_csrf
from .. import model, radar, report, roadmap, scoring

bp = Blueprint("interview", __name__)

_LEVEL_LABELS = [
    (0.0, "Não"),
    (0.25, "Pouco"),
    (0.5, "Parcialmente"),
    (0.75, "Majoritariamente"),
    (1.0, "Sim"),
]


def _conn():
    return webapp_db.get_connection(current_app.config["DATABASE"])


def _owned_assessment_or_404(conn, assessment_id):
    row = webapp_db.get_assessment(conn, assessment_id)
    if row is None or row["user_id"] != session["user_id"]:
        abort(404)
    return row


def _render_question(row, step, total, answers, error):
    code, stream = webapp_db.QUESTION_SEQUENCE[step]
    return render_template(
        "questionnaire.html",
        assessment=row,
        step=step,
        total=total,
        code=code,
        stream=stream,
        stream_name=model.stream_name(code, stream),
        practice_name=model.practice_name(code),
        objectives={lvl: model.level_objective(code, stream, lvl) for lvl in model.LEVELS},
        answers=answers,
        levels=model.LEVELS,
        level_labels=_LEVEL_LABELS,
        error=error,
    )


@bp.route("/assessments/<int:assessment_id>/questionnaire", methods=["GET", "POST"])
@login_required
def questionnaire(assessment_id):
    conn = _conn()
    try:
        row = _owned_assessment_or_404(conn, assessment_id)
        total = len(webapp_db.QUESTION_SEQUENCE)

        if row["status"] == "completed":
            return redirect(url_for("interview.result", assessment_id=assessment_id))

        if request.method == "POST":
            if not validate_csrf(request.form.get("csrf_token")):
                return "Invalid CSRF token", 400

            step = request.form.get("step", type=int)
            if step is None or not (0 <= step < total):
                return "Invalid step", 400

            code, stream = webapp_db.QUESTION_SEQUENCE[step]
            values = {}
            error = None
            for level in model.LEVELS:
                raw = request.form.get(f"level_{level}")
                try:
                    value = float(raw)
                except (TypeError, ValueError):
                    value = None
                if value not in webapp_db.ALLOWED_VALUES:
                    error = "Selecione uma resposta válida para cada nível."
                    break
                values[level] = value

            if error:
                return _render_question(row, step, total, values, error)

            for level, value in values.items():
                webapp_db.upsert_answer(conn, assessment_id, code, stream, level, value)

            if step + 1 >= total:
                webapp_db.mark_completed(conn, assessment_id)
                return redirect(url_for("interview.result", assessment_id=assessment_id))
            return redirect(
                url_for("interview.questionnaire", assessment_id=assessment_id, step=step + 1)
            )

        step = request.args.get("step", type=int)
        if step is None:
            step = webapp_db.next_unanswered_step(conn, assessment_id) or 0
        step = max(0, min(step, total - 1))

        code, stream = webapp_db.QUESTION_SEQUENCE[step]
        existing = webapp_db.get_answers_for_stream(conn, assessment_id, code, stream)
        return _render_question(row, step, total, existing, None)
    finally:
        conn.close()


@bp.route("/assessments/<int:assessment_id>/result")
@login_required
def result(assessment_id):
    conn = _conn()
    try:
        row = _owned_assessment_or_404(conn, assessment_id)
        if row["status"] != "completed":
            return redirect(url_for("interview.questionnaire", assessment_id=assessment_id))
        answers = webapp_db.get_all_answers(conn, assessment_id)
        assessor = webapp_db.get_user_by_id(conn, row["user_id"])
    finally:
        conn.close()

    targets = roadmap.uniform_target(2.0)
    overall = scoring.overall_score(answers)
    function_scores = scoring.function_scores(answers)
    practice_scores = scoring.practice_scores(answers)
    items = roadmap.build(answers, targets)

    target_by_function = {
        f: sum(targets[c] for c in model.practices_in(f)) / len(model.practices_in(f))
        for f in model.BUSINESS_FUNCTIONS
    }
    radar_svg = radar.render(function_scores, targets=target_by_function)

    outdir = os.path.join(current_app.instance_path, "reports", str(assessment_id))
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "radar.svg"), "w", encoding="utf-8") as fh:
        fh.write(radar_svg)

    meta = {
        "organization": row["organization"],
        "assessor": assessor["name"],
        "date": row["assessment_date"],
    }
    markdown_report = report.render_markdown(meta, answers, targets, radar_filename="radar.svg")
    with open(os.path.join(outdir, "report.md"), "w", encoding="utf-8") as fh:
        fh.write(markdown_report)

    return render_template(
        "result.html",
        assessment=row,
        overall=overall,
        function_scores=function_scores,
        practice_scores=practice_scores,
        business_functions=model.BUSINESS_FUNCTIONS,
        practice_codes=model.practice_codes(),
        practice_name=model.practice_name,
        items=items,
        radar_svg=radar_svg,
    )


@bp.route("/assessments/<int:assessment_id>/download/<string:kind>")
@login_required
def download(assessment_id, kind):
    conn = _conn()
    try:
        row = _owned_assessment_or_404(conn, assessment_id)
    finally:
        conn.close()
    if row["status"] != "completed" or kind not in ("report.md", "radar.svg"):
        abort(404)
    path = os.path.join(current_app.instance_path, "reports", str(assessment_id), kind)
    return send_file(path, as_attachment=True)
```

- [ ] **Step 4: Create the questionnaire and result templates**

Create `samm_tool/webapp/templates/questionnaire.html`:

```html
{% extends "base.html" %}
{% block title %}Questionário — {{ practice_name }}{% endblock %}
{% block content %}
<p class="progress">Pergunta {{ step + 1 }} de {{ total }}</p>
<h1>{{ code }} · {{ practice_name }}</h1>
<h2>Stream {{ stream }} — {{ stream_name }}</h2>

{% if error %}<p class="flash">{{ error }}</p>{% endif %}

<form method="post" class="card">
  <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
  <input type="hidden" name="step" value="{{ step }}">

  {% for level in levels %}
  <fieldset>
    <legend>Nível {{ level }}: {{ objectives[level] }}</legend>
    {% for value, label in level_labels %}
    <label class="radio-option">
      <input type="radio" name="level_{{ level }}" value="{{ value }}"
        {% if answers.get(level) == value %}checked{% endif %} required>
      {{ label }}
    </label>
    {% endfor %}
  </fieldset>
  {% endfor %}

  <div class="actions">
    {% if step > 0 %}
    <a class="button"
       href="{{ url_for('interview.questionnaire', assessment_id=assessment['id'], step=step - 1) }}">
      Voltar
    </a>
    {% endif %}
    <button type="submit" class="button primary">Avançar</button>
  </div>
</form>
{% endblock %}
```

Create `samm_tool/webapp/templates/result.html`:

```html
{% extends "base.html" %}
{% block title %}Resultado — {{ assessment['organization'] }}{% endblock %}
{% block content %}
<h1>Resultado da avaliação</h1>
<p>
  <strong>Organização:</strong> {{ assessment['organization'] }} ·
  <strong>Projeto:</strong> {{ assessment['project'] }} ·
  <strong>Entrevistado:</strong> {{ assessment['interviewee'] }} ·
  <strong>Data:</strong> {{ assessment['assessment_date'] }}
</p>

<h2>Maturidade geral: {{ "%.2f"|format(overall) }} / 3.00</h2>
<div class="radar">{{ radar_svg | safe }}</div>

<h2>Pontuação por função de negócio</h2>
<table>
  <thead><tr><th>Função</th><th>Score</th></tr></thead>
  <tbody>
    {% for f in business_functions %}
    <tr><td>{{ f }}</td><td>{{ "%.2f"|format(function_scores[f]) }}</td></tr>
    {% endfor %}
  </tbody>
</table>

<h2>Pontuação por prática</h2>
<table>
  <thead><tr><th>Código</th><th>Prática</th><th>Score</th></tr></thead>
  <tbody>
    {% for code in practice_codes %}
    <tr>
      <td>{{ code }}</td>
      <td>{{ practice_name(code) }}</td>
      <td>{{ "%.2f"|format(practice_scores[code]) }}</td>
    </tr>
    {% endfor %}
  </tbody>
</table>

<h2>Roteiro de melhoria</h2>
{% if items %}
  {% for it in items %}
  <h3>{{ loop.index }}. {{ it.code }} · {{ it.practice }} — gap +{{ "%.2f"|format(it.gap) }}</h3>
  <p>Atual {{ "%.2f"|format(it.current) }} → alvo {{ "%.2f"|format(it.target) }}</p>
  <ul>
    {% for a in it.actions %}
    <li>Stream {{ a.stream }} ({{ a.stream_name }}) → Nível {{ a.next_level }}: {{ a.objective }}</li>
    {% endfor %}
  </ul>
  {% endfor %}
{% else %}
<p>Todas as práticas atingem ou superam a meta. 🎉</p>
{% endif %}

<p class="downloads">
  <a href="{{ url_for('interview.download', assessment_id=assessment['id'], kind='report.md') }}">
    Baixar report.md
  </a>
  ·
  <a href="{{ url_for('interview.download', assessment_id=assessment['id'], kind='radar.svg') }}">
    Baixar radar.svg
  </a>
</p>
{% endblock %}
```

- [ ] **Step 5: Register the new blueprint**

Modify `samm_tool/webapp/__init__.py`: change `from . import auth, db` to `from . import auth, db, interview`, and add `app.register_blueprint(interview.bp)` right after `app.register_blueprint(auth.bp)`.

- [ ] **Step 6: Run the tests to verify they pass**

Run: `pytest tests/webapp/ -v`
Expected: all tests PASS, including every test from Tasks 1–3.

- [ ] **Step 7: Lint**

Run: `ruff check .`
Expected: no errors.

- [ ] **Step 8: Commit**

```bash
git add samm_tool/webapp/interview.py samm_tool/webapp/templates/questionnaire.html \
        samm_tool/webapp/templates/result.html samm_tool/webapp/__init__.py \
        tests/webapp/test_questionnaire_and_result.py
git commit -m "$(cat <<'EOF'
Add the questionnaire flow and results page

One stream (3 levels) per screen, 30 screens total in canonical
practice x stream order. Completing the last screen marks the
assessment completed and redirects to /result, which reuses the
existing scoring/roadmap/radar/report modules unmodified against
answers sourced from SQLite. Free-text fields only ever reach HTML
through Jinja2's auto-escaping.
EOF
)"
```

---

## Task 4: New-assessment intake form

**Files:**
- Modify: `samm_tool/webapp/interview.py` (add `new_assessment` route)
- Create: `samm_tool/webapp/templates/new_assessment.html`
- Test: `tests/webapp/test_new_assessment.py`

**Interfaces:**
- Consumes: `interview._conn()`, `webapp_db.create_assessment`, `auth.login_required`, `auth.validate_csrf` (all already defined).
- Produces: `GET/POST /assessments/new`, endpoint name `interview.new_assessment` (used by Task 5's dashboard template).

- [ ] **Step 1: Write the failing tests**

Create `tests/webapp/test_new_assessment.py`:

```python
from samm_tool.webapp import db


def test_anonymous_user_is_redirected_to_login(client):
    response = client.get("/assessments/new")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_valid_submission_creates_assessment_and_redirects_to_first_question(
    app, logged_in_client
):
    response = logged_in_client.post(
        "/assessments/new",
        data={
            "csrf_token": "x",
            "organization": "TargetOrg",
            "project": "ProjX",
            "interviewee": "Bob",
            "assessment_date": "2026-07-22",
        },
    )
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/questionnaire?step=0")

    conn = db.get_connection(app.config["DATABASE"])
    with conn:
        row = conn.execute(
            "SELECT * FROM assessments WHERE organization = ?", ("TargetOrg",)
        ).fetchone()
    conn.close()
    assert row["project"] == "ProjX"
    assert row["status"] == "in_progress"


def test_missing_field_reredners_form_without_creating_assessment(app, logged_in_client):
    response = logged_in_client.post(
        "/assessments/new",
        data={"csrf_token": "x", "organization": "", "project": "ProjX",
              "interviewee": "Bob", "assessment_date": "2026-07-22"},
    )
    assert response.status_code == 200
    conn = db.get_connection(app.config["DATABASE"])
    count = conn.execute("SELECT COUNT(*) AS n FROM assessments").fetchone()["n"]
    conn.close()
    assert count == 0
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `pytest tests/webapp/test_new_assessment.py -v`
Expected: FAIL — `/assessments/new` 404s (route doesn't exist yet).

- [ ] **Step 3: Add the route to `samm_tool/webapp/interview.py`**

Add these imports to the top of the file (merge with the existing `from flask import ...` line so `render_template`/`redirect`/`request`/`session`/`url_for` aren't imported twice):

```python
from flask import Blueprint, abort, current_app, redirect, render_template, request, send_file
from flask import session, url_for
```

(this line already exists from Task 3 — no change needed here, just confirming it already covers everything `new_assessment` needs.)

Append this route function anywhere after `_conn()` is defined (e.g. right before `questionnaire()`):

```python
@bp.route("/assessments/new", methods=["GET", "POST"])
@login_required
def new_assessment():
    if request.method == "POST":
        if not validate_csrf(request.form.get("csrf_token")):
            return "Invalid CSRF token", 400

        organization = request.form.get("organization", "").strip()
        project = request.form.get("project", "").strip()
        interviewee = request.form.get("interviewee", "").strip()
        assessment_date = request.form.get("assessment_date", "").strip()

        if not all([organization, project, interviewee, assessment_date]):
            return render_template("new_assessment.html", error="Preencha todos os campos.")

        conn = _conn()
        try:
            assessment_id = webapp_db.create_assessment(
                conn, session["user_id"], organization, project, interviewee, assessment_date
            )
        finally:
            conn.close()
        return redirect(
            url_for("interview.questionnaire", assessment_id=assessment_id, step=0)
        )

    return render_template("new_assessment.html", error=None)
```

- [ ] **Step 4: Create `samm_tool/webapp/templates/new_assessment.html`**

```html
{% extends "base.html" %}
{% block title %}Nova avaliação{% endblock %}
{% block content %}
<h1>Nova avaliação</h1>
{% if error %}<p class="flash">{{ error }}</p>{% endif %}
<form method="post" class="card">
  <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
  <label>Organização<input type="text" name="organization" required autofocus></label>
  <label>Projeto<input type="text" name="project" required></label>
  <label>Entrevistado<input type="text" name="interviewee" required></label>
  <label>Data<input type="date" name="assessment_date" required></label>
  <button type="submit" class="button primary">Iniciar entrevista</button>
</form>
{% endblock %}
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `pytest tests/webapp/ -v`
Expected: all tests PASS.

- [ ] **Step 6: Lint**

Run: `ruff check .`
Expected: no errors.

- [ ] **Step 7: Commit**

```bash
git add samm_tool/webapp/interview.py samm_tool/webapp/templates/new_assessment.html \
        tests/webapp/test_new_assessment.py
git commit -m "$(cat <<'EOF'
Add the new-assessment intake form

Collects Organização/Projeto/Entrevistado/Data, creates an
in_progress assessment row, and redirects straight into the first
questionnaire screen.
EOF
)"
```

---

## Task 5: Dashboard ("Minhas avaliações")

**Files:**
- Modify: `samm_tool/webapp/interview.py` (add `dashboard` route at `/`)
- Create: `samm_tool/webapp/templates/dashboard.html`
- Test: `tests/webapp/test_dashboard.py`

**Interfaces:**
- Consumes: `webapp_db.list_completed_assessments`, `webapp_db.get_in_progress_assessment`, `interview.new_assessment`/`interview.questionnaire`/`interview.result` endpoints (all exist by now).
- Produces: `GET /` (endpoint `interview.dashboard`) — this is the literal `"/"` that `auth.py`'s post-login/post-register redirects have targeted since Task 2.

- [ ] **Step 1: Write the failing tests**

Create `tests/webapp/test_dashboard.py`:

```python
from samm_tool.webapp import db


def test_anonymous_user_is_redirected_to_login(client):
    response = client.get("/")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_empty_dashboard_shows_no_assessments_message(logged_in_client):
    response = logged_in_client.get("/")
    assert response.status_code == 200
    assert "Nenhuma avaliação concluída".encode("utf-8") in response.data
    assert b"Continuar" not in response.data


def test_dashboard_shows_continue_button_for_in_progress_assessment(app, logged_in_client):
    conn = db.get_connection(app.config["DATABASE"])
    user = db.get_user_by_email(conn, "ana@example.com")
    aid = db.create_assessment(conn, user["id"], "TargetOrg", "ProjX", "Bob", "2026-07-22")
    conn.close()

    response = logged_in_client.get("/")
    assert response.status_code == 200
    assert b"Continuar" in response.data
    assert f"/assessments/{aid}/questionnaire".encode("utf-8") in response.data


def test_dashboard_lists_completed_assessments(app, logged_in_client):
    conn = db.get_connection(app.config["DATABASE"])
    user = db.get_user_by_email(conn, "ana@example.com")
    aid = db.create_assessment(conn, user["id"], "TargetOrg", "ProjX", "Bob", "2026-07-22")
    db.mark_completed(conn, aid)
    conn.close()

    response = logged_in_client.get("/")
    assert response.status_code == 200
    assert b"TargetOrg" in response.data
    assert f"/assessments/{aid}/result".encode("utf-8") in response.data
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `pytest tests/webapp/test_dashboard.py -v`
Expected: FAIL — `/` 404s (no route registered for it yet).

- [ ] **Step 3: Add the route to `samm_tool/webapp/interview.py`**

Append this route function anywhere after `_conn()` is defined:

```python
@bp.route("/")
@login_required
def dashboard():
    conn = _conn()
    try:
        completed = webapp_db.list_completed_assessments(conn, session["user_id"])
        in_progress = webapp_db.get_in_progress_assessment(conn, session["user_id"])
    finally:
        conn.close()
    return render_template("dashboard.html", completed=completed, in_progress=in_progress)
```

- [ ] **Step 4: Create `samm_tool/webapp/templates/dashboard.html`**

```html
{% extends "base.html" %}
{% block title %}Minhas avaliações{% endblock %}
{% block content %}
<h1>Minhas avaliações</h1>

{% if in_progress %}
<section class="card">
  <h2>Entrevista em andamento</h2>
  <p>{{ in_progress['organization'] }} · {{ in_progress['project'] }}</p>
  <a class="button primary"
     href="{{ url_for('interview.questionnaire', assessment_id=in_progress['id']) }}">
    Continuar
  </a>
</section>
{% endif %}

<a class="button" href="{{ url_for('interview.new_assessment') }}">Nova avaliação</a>

<h2>Avaliações concluídas</h2>
{% if completed %}
<ul class="assessment-list">
  {% for a in completed %}
  <li>
    <a href="{{ url_for('interview.result', assessment_id=a['id']) }}">
      {{ a['organization'] }} · {{ a['project'] }} ({{ a['assessment_date'] }})
    </a>
  </li>
  {% endfor %}
</ul>
{% else %}
<p>Nenhuma avaliação concluída ainda.</p>
{% endif %}
{% endblock %}
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `pytest tests/webapp/ -v`
Expected: all tests PASS.

- [ ] **Step 6: Lint**

Run: `ruff check .`
Expected: no errors.

- [ ] **Step 7: Commit**

```bash
git add samm_tool/webapp/interview.py samm_tool/webapp/templates/dashboard.html \
        tests/webapp/test_dashboard.py
git commit -m "$(cat <<'EOF'
Add the dashboard landing page

Lists the user's completed assessments, offers a Continuar button
for an in-progress one, and a Nova avaliação button — this is the
"/" every login/register redirect has pointed at since auth was
added.
EOF
)"
```

---

## Task 6: Visual polish

**Files:**
- Create: `samm_tool/webapp/static/style.css`
- Delete: `samm_tool/webapp/static/.gitkeep` (no longer needed once a real file lives in `static/`)
- Test: `tests/webapp/test_static.py`

**Interfaces:**
- Consumes: the `class="..."` names already used across every template built in Tasks 2–5 (`topbar`, `brand`, `container`, `card`, `button`, `primary`, `link-button`, `inline-form`, `radio-option`, `actions`, `progress`, `flash`, `assessment-list`, `radar`, `downloads`).
- Produces: `/static/style.css` served by Flask's built-in static handler (no new route needed).

- [ ] **Step 1: Write the failing test**

Create `tests/webapp/test_static.py`:

```python
def test_stylesheet_is_served(client):
    response = client.get("/static/style.css")
    assert response.status_code == 200
    assert "css" in response.headers["Content-Type"]
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `pytest tests/webapp/test_static.py -v`
Expected: FAIL — 404, since `style.css` doesn't exist yet.

- [ ] **Step 3: Create `samm_tool/webapp/static/style.css`**

```css
:root {
  --color-bg: #f6f8fa;
  --color-surface: #ffffff;
  --color-border: #d0d7de;
  --color-text: #24292f;
  --color-text-muted: #57606a;
  --color-primary: #0a66c2;
  --color-primary-hover: #084a8f;
  --color-danger: #cf222e;
  --radius: 8px;
  --shadow: 0 1px 3px rgba(27, 31, 36, 0.08);
  font-size: 16px;
}

* { box-sizing: border-box; }

body {
  margin: 0;
  background: var(--color-bg);
  color: var(--color-text);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  line-height: 1.5;
}

.topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 1rem 2rem;
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border);
}

.brand { font-weight: 700; font-size: 1.1rem; }

.topbar nav { display: flex; align-items: center; gap: 1.25rem; }

.container { max-width: 780px; margin: 0 auto; padding: 2rem; }

h1 { font-size: 1.6rem; margin-bottom: 0.25rem; }
h2 { font-size: 1.2rem; margin-top: 2rem; color: var(--color-text-muted); }

.card {
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
  padding: 1.25rem 1.5rem;
  box-shadow: var(--shadow);
  margin-bottom: 1.5rem;
}

form label { display: block; margin-bottom: 1rem; font-weight: 600; font-size: 0.9rem; }

form input[type="text"],
form input[type="email"],
form input[type="password"],
form input[type="date"] {
  display: block;
  width: 100%;
  margin-top: 0.35rem;
  padding: 0.55rem 0.7rem;
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
  font-size: 1rem;
  font-weight: 400;
}

fieldset {
  border: 1px solid var(--color-border);
  border-radius: var(--radius);
  padding: 1rem 1.25rem;
  margin-bottom: 1rem;
}

legend { font-weight: 600; padding: 0 0.4rem; }

.radio-option {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  margin: 0.35rem 1rem 0.35rem 0;
  font-weight: 400;
  font-size: 0.95rem;
}

.button, button {
  display: inline-block;
  padding: 0.55rem 1.1rem;
  border-radius: var(--radius);
  border: 1px solid var(--color-border);
  background: var(--color-surface);
  color: var(--color-text);
  font-size: 0.95rem;
  font-weight: 600;
  cursor: pointer;
  text-decoration: none;
}

.button.primary, button[type="submit"] {
  background: var(--color-primary);
  border-color: var(--color-primary);
  color: white;
}

.button.primary:hover, button[type="submit"]:hover { background: var(--color-primary-hover); }

.link-button {
  background: none;
  border: none;
  color: var(--color-text-muted);
  font-weight: 400;
  padding: 0;
  cursor: pointer;
}

.inline-form { display: inline; }

.actions { display: flex; gap: 0.75rem; margin-top: 1.5rem; }

.progress {
  color: var(--color-text-muted);
  font-size: 0.85rem;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.flash {
  background: #fff1f0;
  border: 1px solid var(--color-danger);
  color: var(--color-danger);
  padding: 0.6rem 0.9rem;
  border-radius: var(--radius);
  margin-bottom: 1rem;
}

table { width: 100%; border-collapse: collapse; margin-bottom: 1rem; }

th, td { text-align: left; padding: 0.5rem 0.75rem; border-bottom: 1px solid var(--color-border); }

.radar { display: flex; justify-content: center; margin: 1.5rem 0; }
.radar svg { max-width: 100%; height: auto; }

.assessment-list { list-style: none; padding: 0; }
.assessment-list li { padding: 0.75rem 0; border-bottom: 1px solid var(--color-border); }

.downloads { margin-top: 2rem; font-size: 0.9rem; }
```

- [ ] **Step 4: Remove the now-unneeded placeholder**

Run: `git rm samm_tool/webapp/static/.gitkeep`

- [ ] **Step 5: Run the test to verify it passes**

Run: `pytest tests/webapp/test_static.py -v`
Expected: PASS.

- [ ] **Step 6: Manually verify the look in a browser**

Run: `samm-tool web --debug`, then open `http://127.0.0.1:5000` and walk through register → login → nova avaliação → answer a few questions → back/forward → finish all 30 → result page → download both files. Confirm the layout reads as intentional (consistent spacing, legible forms, radar chart not clipped) in both a normal window and a narrow one. Stop the dev server (Ctrl-C) when done.

- [ ] **Step 7: Run the full test suite and lint**

Run: `pytest -q && ruff check .`
Expected: all tests PASS, no lint errors.

- [ ] **Step 8: Commit**

```bash
git add samm_tool/webapp/static/style.css tests/webapp/test_static.py
git commit -m "$(cat <<'EOF'
Add a cohesive stylesheet for the web interview app

Card-based layout, consistent spacing/typography scale, and styled
forms/buttons/tables so the app reads as intentional rather than
unstyled Flask defaults.
EOF
)"
```

---

## Task 7: Documentation and final verification

**Files:**
- Modify: `README.md`

**Interfaces:**
- None (documentation only).

- [ ] **Step 1: Document the web app in `README.md`**

Add a new section to `README.md`, right after the existing `## Usage` section and before `## Example`:

```markdown
## Web interview app

For live interviews, run the app with a browser-based flow instead of
hand-editing `assessment.yaml`:

```bash
pip install -e ".[web]"   # installs Flask
samm-tool web             # http://127.0.0.1:5000
```

Register a user (name, cargo, organização, e-mail, senha), log in, start a
new interview (organização, projeto, entrevistado, data), and answer the 15
SAMM practices one stream at a time — next/back navigation, autosaved to a
local SQLite database at `instance/samm.db`. Closing the browser mid-interview
is safe: logging back in resumes exactly where you left off. Finishing the
last question shows the maturity scores, roadmap, and SVG radar immediately,
with `report.md`/`radar.svg` available as downloads.

This is an additional way to use the toolkit — the YAML/CLI workflow above
keeps working exactly as documented, and doesn't require Flask.
```

- [ ] **Step 2: Run the full test suite one more time**

Run: `pytest -q`
Expected: every test across `tests/test_toolkit.py` and `tests/webapp/` PASSES.

- [ ] **Step 3: Lint one more time**

Run: `ruff check .`
Expected: no errors.

- [ ] **Step 4: Re-run the existing CLI smoke test to confirm nothing regressed**

Run:
```bash
samm-tool report examples/example-assessment.yaml \
  --target examples/target-profile.yaml --outdir /tmp/samm-report
test -f /tmp/samm-report/report.md
test -f /tmp/samm-report/radar.svg
```
Expected: both files exist, no errors (this mirrors the CI workflow's own smoke test in `.github/workflows/ci.yml`).

- [ ] **Step 5: Commit**

```bash
git add README.md
git commit -m "$(cat <<'EOF'
Document the web interview app in the README

Covers install (pip install -e '.[web]'), samm-tool web, the
register -> login -> interview -> result flow, and that the
existing YAML/CLI workflow is unaffected.
EOF
)"
```
