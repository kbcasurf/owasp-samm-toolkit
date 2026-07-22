# Web interview app — design spec

Date: 2026-07-22

## Problem

Today a SAMM v2 gap-analysis assessment must be filled out offline and typed
into `assessment.yaml` by hand before the toolkit can score it. This is
error-prone and awkward during a live interview. We want a local web
application that lets an interviewer register, start an interview session,
answer the 15 SAMM practices one stream at a time, and see the maturity
report + radar chart immediately at the end — with answers persisted in
SQLite instead of hand-edited YAML.

## Goals

- Login + basic registration (name, role, organization, email, password).
- Record interview intake data (organization being assessed, project,
  interviewee, date).
- Present the SAMM questionnaire one stream at a time (30 screens: 15
  practices × streams A/B), each showing the 3 maturity-level items with the
  standard SAMM answer scale (0 / 0.25 / 0.5 / 0.75 / 1.0), with
  next/back navigation, persisting to SQLite after every step.
- Resume an in-progress interview automatically on next login.
- Show a results page at the end: scores, roadmap, and the SVG radar,
  plus downloadable `report.md` / `radar.svg`.
- Keep the existing YAML/CLI workflow (`samm-tool init/score/roadmap/report`)
  fully working, unchanged, for scripted/offline use.

## Non-goals

- Multi-tenant sharing of assessments between users (each user only sees
  their own).
- Editing/deleting historical assessments, or re-opening a *completed*
  interview for changes.
- Rate limiting, account lockout, email verification, password reset.
- Replacing matplotlib-free SVG rendering or the Markdown report generator.

## Architecture

A new `samm_tool/webapp/` package sits alongside the existing pure-Python
modules and reuses them as a library — it does not modify `scoring.py`,
`roadmap.py`, `report.py`, `radar.py`, or `model.py`. The only new thing they
need is an `answers` dict in the same shape `assessment.load()` already
produces (`{code: {stream: {level: value}}}`); the web app builds that dict
from SQLite instead of YAML.

```
samm_tool/
  webapp/
    __init__.py       # Flask app factory (create_app)
    db.py             # sqlite3 stdlib: schema init, connection helper, queries
    auth.py           # register/login/logout routes, password hashing, CSRF helper, login_required
    interview.py       # dashboard, new-assessment, questionnaire, result routes
    templates/
      base.html
      login.html
      register.html
      dashboard.html
      new_assessment.html
      questionnaire.html
      result.html
    static/
      style.css
  cli.py               # gains a `web` subcommand that calls webapp.create_app().run(...)
```

- **Dependency**: Flask is added as an optional extra (`pip install -e '.[web]'`),
  so the existing YAML/CLI path stays dependency-free (just PyYAML).
- **Storage**: raw `sqlite3` (stdlib), no ORM — matches the project's existing
  "no heavy dependencies" ethos (radar.py is already hand-rolled SVG with no
  matplotlib). Schema is created with `CREATE TABLE IF NOT EXISTS` in
  `db.py`, run once at app startup — no migration framework needed for 3
  stable tables.
- **DB file**: `instance/samm.db`, Flask's standard instance-folder
  convention, auto-created on first run.

## Data model (SQLite)

```sql
CREATE TABLE users (
    id            INTEGER PRIMARY KEY,
    name          TEXT NOT NULL,
    role          TEXT NOT NULL,        -- cargo
    organization  TEXT NOT NULL,        -- assessor's own org
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at    TEXT NOT NULL
);

CREATE TABLE assessments (
    id              INTEGER PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id),
    organization    TEXT NOT NULL,      -- org being assessed
    project         TEXT NOT NULL,
    interviewee     TEXT NOT NULL,
    assessment_date TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'in_progress', -- in_progress|completed
    created_at      TEXT NOT NULL,
    completed_at    TEXT
);

CREATE TABLE answers (
    assessment_id INTEGER NOT NULL REFERENCES assessments(id),
    practice_code TEXT NOT NULL,   -- e.g. SM
    stream        TEXT NOT NULL,  -- A|B
    level         INTEGER NOT NULL, -- 1|2|3
    value         REAL NOT NULL,   -- 0/0.25/0.5/0.75/1.0
    PRIMARY KEY (assessment_id, practice_code, stream, level)
);
```

Answers are upserted (`INSERT ... ON CONFLICT DO UPDATE`) per step. There is
no separate "current step" column: the questionnaire's progress is derived
by walking the canonical `(practice_code, stream)` sequence from
`model.practice_codes() × model.STREAMS` and finding the first pair with no
row in `answers` for that assessment — that is "resume here." When every
pair has a row, the assessment is complete.

## Authentication & security

Sized for a locally-run, single-machine tool — enough hygiene to not be
careless, without over-engineering:

- Passwords hashed with `werkzeug.security.generate_password_hash` /
  `check_password_hash` (PBKDF2-SHA256) — ships with Flask, no new
  dependency. Minimum password length: 8 characters.
- Sessions use Flask's built-in signed cookie session. `SECRET_KEY` is a
  random value generated on first run and persisted at
  `instance/secret_key` (read if present, otherwise created), so sessions
  survive app restarts.
- CSRF protection is hand-rolled (no Flask-WTF dependency): a per-session
  token is generated at login, embedded as a hidden field in every POST
  form, and verified on submit.
- `login_required` decorator on all routes except `/login` and `/register`,
  redirecting to `/login` (with a `next` param) when unauthenticated.
- Explicitly out of scope: rate limiting / lockout, email verification,
  password reset — not justified for a local single-user tool.
- **XSS note**: organization/project/interviewee/name/role are free-text
  user input. The results page is a proper Jinja2 template (auto-escaping
  on) rather than dumping raw Markdown/HTML — user-supplied text is only
  ever inserted through Jinja2 variable interpolation, never via `|safe` or
  string concatenation into HTML.

## Page flow / routes

1. **`/login`**, **`/register`** — public. Register collects name, role,
   organization, email, password; creates a `users` row and logs in.
2. **`/` (dashboard, "Minhas avaliações")** — landing page after login.
   Lists the current user's *completed* assessments (link to each result),
   shows a "Continuar" button if an *in-progress* assessment exists, and a
   "Nova avaliação" button.
3. **`/assessments/new`** — form for Organização/Projeto/Entrevistado/Data.
   On submit, creates an `assessments` row (`status='in_progress'`) and
   redirects straight into the questionnaire at step 0.
4. **`/assessments/<id>/questionnaire?step=N`** — the single questionnaire
   page. GET renders stream N (0..29 across the canonical practice×stream
   order) with its 3 level items, pre-filled from `answers` if already
   present. POST ("Avançar") validates all 3 levels are one of the allowed
   values, upserts them, and redirects to step N+1 — or, if N was the last
   step (29), marks the assessment `completed` and redirects to the result
   page. "Voltar" navigates to step N-1 without requiring the current step
   to be filled in.
5. **`/assessments/<id>/result`** — only reachable once `status='completed'`
   (redirects to the questionnaire otherwise). Renders overall/function/
   practice scores, the improvement roadmap, and the SVG radar inline,
   using `scoring.py` / `roadmap.py` / `radar.py` unmodified against the
   answers dict built from SQLite. Also writes `report.md` and `radar.svg`
   to disk (via the existing `report.py` / `radar.py`, same as the CLI
   `report` command) and offers them as download links.

All `/assessments/<id>/...` routes check `assessments.user_id` against the
logged-in user and 404/redirect otherwise (per-user data isolation).

## CLI integration

`samm-tool web [--host 127.0.0.1] [--port 5000]` starts the Flask dev
server via `webapp.create_app().run(...)`. Existing `init`/`score`/
`roadmap`/`report` subcommands are untouched and keep working against
`assessment.yaml` exactly as today.

## Testing

- `tests/test_toolkit.py` (existing, YAML/CLI path) stays as-is.
- New tests using Flask's test client: register/login flow, CSRF
  enforcement, questionnaire step navigation (forward validation, backward
  no-op-save, resume-on-login), per-user data isolation, and result-page
  generation (scores match what the existing `scoring`/`roadmap` functions
  compute for the same answers via the YAML path, to guarantee the two
  paths agree).
- New tests for `db.py`: schema creation is idempotent, upsert semantics,
  progress-derivation logic (first unanswered pair in canonical order).

## Visual design

The UI should look intentional, not like unstyled Flask/Jinja2 defaults —
implementation will use the `frontend-design` skill when building
`static/style.css` and the templates to make deliberate typography/layout/
color choices rather than framework-default styling.
