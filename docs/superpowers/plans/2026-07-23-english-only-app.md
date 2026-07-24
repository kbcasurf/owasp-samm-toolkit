# English-only app Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Translate all remaining Portuguese content in the web interview app (templates, flash/validation messages, README manual) to English, so the whole application is a single, consistent language.

**Architecture:** Text-only change. No routes, templates structure, schema, or logic changes — only the literal strings rendered to the user (HTML template copy, Python-side flash/validation strings, and the corresponding test assertions) and the README's `## Web interview app` section.

**Tech Stack:** Flask, Jinja2 templates, pytest.

## Global Constraints

- English is the single, standard language across the entire app: web UI templates, flash/validation messages, the CLI Markdown report, and the `README.md` user manual. No language selector, no per-user or per-server language configuration is introduced.
- `samm_tool/model.py`, `samm_tool/report.py`, and `samm_tool/cli.py` are NOT modified by this plan — they are already English and already match official OWASP SAMM terminology.
- Do NOT change `"Invalid CSRF token"` or `"Invalid step"` in `samm_tool/webapp/auth.py` / `samm_tool/webapp/interview.py` — these are raw protocol-error responses, already in English, out of scope.
- Do NOT translate `docs/superpowers/specs/2026-07-22-web-interview-app-design.md` or `docs/superpowers/plans/2026-07-22-web-interview-app.md` — historical process artifacts, left as-is.
- This is a text-only change: no behavioral, structural, or architectural change of any kind.
- The `_LEVEL_LABELS` mapping in `samm_tool/webapp/interview.py` must become exactly:

  | Value | Current (pt) | New (en) |
  |---|---|---|
  | 0.0 | Não | No |
  | 0.25 | Pouco | Slightly |
  | 0.5 | Parcialmente | Partially |
  | 0.75 | Majoritariamente | Mostly |
  | 1.0 | Sim | Yes |

- Punctuation characters that are not language content — the middle dot `·` used as a separator, the em dash `—`, and the 🎉 emoji — are not Portuguese and must NOT be "translated" or removed; only actual words change.
- "Stream" and "Score" in the templates are already English words used as-is in the current (untranslated) app; they stay unchanged.

---

### Task 1: Site shell & auth (base.html, login.html, register.html, auth.py)

**Files:**
- Modify: `samm_tool/webapp/templates/base.html`
- Modify: `samm_tool/webapp/templates/login.html`
- Modify: `samm_tool/webapp/templates/register.html`
- Modify: `samm_tool/webapp/auth.py`
- Test: `tests/webapp/test_auth.py`

**Interfaces:**
- Consumes: nothing from other tasks.
- Produces: nothing later tasks depend on (each task's translated strings are independent literals).

- [ ] **Step 1: Update the test assertion that checks the (currently Portuguese) duplicate-email error message**

In `tests/webapp/test_auth.py`, change line 26:

```python
    assert "cadastrado".encode("utf-8") in response.data
```

to:

```python
    assert b"already registered" in response.data
```

- [ ] **Step 2: Run the auth test file to confirm the updated assertion fails against the current (untranslated) app**

Run: `pytest tests/webapp/test_auth.py -v`
Expected: `test_register_rejects_duplicate_email` FAILS (assertion no longer matches the Portuguese string still in `auth.py`). All other tests in the file PASS.

- [ ] **Step 3: Translate `base.html`**

Replace the full file content with:

```html
<!doctype html>
<html lang="en">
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
      <a href="/">My assessments</a>
      <form action="{{ url_for('auth.logout') }}" method="post" class="inline-form">
        <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
        <button type="submit" class="link-button">Log out</button>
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

- [ ] **Step 4: Translate `login.html`**

Replace the full file content with:

```html
{% extends "base.html" %}
{% block title %}Log in{% endblock %}
{% block content %}
<h1>Log in</h1>
<form method="post" class="card">
  <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
  <label>Email<input type="email" name="email" required autofocus></label>
  <label>Password<input type="password" name="password" required></label>
  <button type="submit" class="button primary">Log in</button>
</form>
<p>Don't have an account? <a href="{{ url_for('auth.register') }}">Sign up</a></p>
{% endblock %}
```

- [ ] **Step 5: Translate `register.html`**

Replace the full file content with:

```html
{% extends "base.html" %}
{% block title %}Sign up{% endblock %}
{% block content %}
<h1>Sign up</h1>
<form method="post" class="card">
  <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
  <label>Name<input type="text" name="name" required autofocus></label>
  <label>Role<input type="text" name="role" required></label>
  <label>Organization<input type="text" name="organization" required></label>
  <label>Email<input type="email" name="email" required></label>
  <label>Password (minimum 8 characters)<input type="password" name="password" minlength="8" required></label>
  <button type="submit" class="button primary">Sign up</button>
</form>
<p>Already have an account? <a href="{{ url_for('auth.login') }}">Log in</a></p>
{% endblock %}
```

- [ ] **Step 6: Translate the flash/validation strings in `auth.py`**

In `samm_tool/webapp/auth.py`, apply these four exact replacements:

```python
        if not all([name, role, organization, email, password]):
            error = "Preencha todos os campos."
        elif len(password) < MIN_PASSWORD_LENGTH:
            error = f"A senha deve ter ao menos {MIN_PASSWORD_LENGTH} caracteres."
```
becomes:
```python
        if not all([name, role, organization, email, password]):
            error = "Please fill in all fields."
        elif len(password) < MIN_PASSWORD_LENGTH:
            error = f"Password must be at least {MIN_PASSWORD_LENGTH} characters."
```

```python
            except sqlite3.IntegrityError:
                error = f"O e-mail {email} já está cadastrado."
```
becomes:
```python
            except sqlite3.IntegrityError:
                error = f"Email {email} is already registered."
```

```python
        if user is None or not verify_password(user["password_hash"], password):
            flash("E-mail ou senha inválidos.")
```
becomes:
```python
        if user is None or not verify_password(user["password_hash"], password):
            flash("Invalid email or password.")
```

- [ ] **Step 7: Run the auth test file again to confirm it passes**

Run: `pytest tests/webapp/test_auth.py -v`
Expected: all tests PASS.

- [ ] **Step 8: Commit**

```bash
git add samm_tool/webapp/templates/base.html samm_tool/webapp/templates/login.html samm_tool/webapp/templates/register.html samm_tool/webapp/auth.py tests/webapp/test_auth.py
git commit -m "i18n: translate site shell and auth flow to English"
```

---

### Task 2: Dashboard & new-assessment entry (dashboard.html, new_assessment.html, interview.py new_assessment error)

**Files:**
- Modify: `samm_tool/webapp/templates/dashboard.html`
- Modify: `samm_tool/webapp/templates/new_assessment.html`
- Modify: `samm_tool/webapp/interview.py`
- Test: `tests/webapp/test_dashboard.py`

**Interfaces:**
- Consumes: nothing from other tasks.
- Produces: nothing later tasks depend on. Note `samm_tool/webapp/interview.py` is also touched by Task 3, on different lines (the `new_assessment` view here vs. `_LEVEL_LABELS` and the `questionnaire` view there) — no overlap.

- [ ] **Step 1: Update the dashboard test assertions to the expected English copy**

In `tests/webapp/test_dashboard.py`, change lines 13-14:

```python
    assert "Nenhuma avaliação concluída".encode("utf-8") in response.data
    assert b"Continuar" not in response.data
```

to:

```python
    assert b"No completed assessments yet" in response.data
    assert b"Continue" not in response.data
```

And change line 25:

```python
    assert b"Continuar" in response.data
```

to:

```python
    assert b"Continue" in response.data
```

- [ ] **Step 2: Run the dashboard test file to confirm it fails against the current (untranslated) app**

Run: `pytest tests/webapp/test_dashboard.py -v`
Expected: `test_empty_dashboard_shows_no_assessments_message` and `test_dashboard_shows_continue_button_for_in_progress_assessment` FAIL.

- [ ] **Step 3: Translate `dashboard.html`**

Replace the full file content with:

```html
{% extends "base.html" %}
{% block title %}My assessments{% endblock %}
{% block content %}
<h1>My assessments</h1>

{% if in_progress %}
<section class="card">
  <h2>Assessment in progress</h2>
  <p>{{ in_progress['organization'] }} · {{ in_progress['project'] }}</p>
  <a class="button primary"
     href="{{ url_for('interview.questionnaire', assessment_id=in_progress['id']) }}">
    Continue
  </a>
</section>
{% endif %}

<a class="button" href="{{ url_for('interview.new_assessment') }}">New assessment</a>

<h2>Completed assessments</h2>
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
<p>No completed assessments yet.</p>
{% endif %}
{% endblock %}
```

- [ ] **Step 4: Translate `new_assessment.html`**

Replace the full file content with:

```html
{% extends "base.html" %}
{% block title %}New assessment{% endblock %}
{% block content %}
<h1>New assessment</h1>
{% if error %}<p class="flash">{{ error }}</p>{% endif %}
<form method="post" class="card">
  <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
  <label>Organization<input type="text" name="organization" required autofocus></label>
  <label>Project<input type="text" name="project" required></label>
  <label>Interviewee<input type="text" name="interviewee" required></label>
  <label>Date<input type="date" name="assessment_date" required></label>
  <button type="submit" class="button primary">Start interview</button>
</form>
{% endblock %}
```

- [ ] **Step 5: Translate the `new_assessment` view's validation error in `interview.py`**

In `samm_tool/webapp/interview.py`, apply this exact replacement:

```python
        if not all([organization, project, interviewee, assessment_date]):
            return render_template(
                "new_assessment.html", error="Preencha todos os campos."
            )
```
becomes:
```python
        if not all([organization, project, interviewee, assessment_date]):
            return render_template(
                "new_assessment.html", error="Please fill in all fields."
            )
```

- [ ] **Step 6: Run the dashboard and new-assessment test files again to confirm they pass**

Run: `pytest tests/webapp/test_dashboard.py tests/webapp/test_new_assessment.py -v`
Expected: all tests PASS.

- [ ] **Step 7: Commit**

```bash
git add samm_tool/webapp/templates/dashboard.html samm_tool/webapp/templates/new_assessment.html samm_tool/webapp/interview.py tests/webapp/test_dashboard.py
git commit -m "i18n: translate dashboard and new-assessment screens to English"
```

---

### Task 3: Questionnaire (questionnaire.html, interview.py _LEVEL_LABELS + questionnaire validation error)

**Files:**
- Modify: `samm_tool/webapp/templates/questionnaire.html`
- Modify: `samm_tool/webapp/interview.py`
- Test: `tests/webapp/test_questionnaire_and_result.py`

**Interfaces:**
- Consumes: nothing from other tasks. `interview.py` was also touched by Task 2 (different lines: the `new_assessment` view there vs. `_LEVEL_LABELS` and the `questionnaire` view here) — no overlap, and Task 2 must already be committed before this task starts since both edit the same file.
- Produces: nothing later tasks depend on.

- [ ] **Step 1: Update the questionnaire test assertion to the expected English copy**

In `tests/webapp/test_questionnaire_and_result.py`, change line 23:

```python
    assert "Pergunta 1 de 30".encode("utf-8") in response.data
```

to:

```python
    assert b"Question 1 of 30" in response.data
```

- [ ] **Step 2: Run the questionnaire/result test file to confirm it fails against the current (untranslated) app**

Run: `pytest tests/webapp/test_questionnaire_and_result.py -v`
Expected: `test_questionnaire_shows_first_question_by_default` FAILS. All other tests in the file PASS.

- [ ] **Step 3: Translate `questionnaire.html`**

Replace the full file content with:

```html
{% extends "base.html" %}
{% block title %}Questionnaire — {{ practice_name }}{% endblock %}
{% block content %}
<p class="progress">Question {{ step + 1 }} of {{ total }}</p>
<h1>{{ code }} · {{ practice_name }}</h1>
<h2>Stream {{ stream }} — {{ stream_name }}</h2>

{% if error %}<p class="flash">{{ error }}</p>{% endif %}

<form method="post" class="card">
  <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
  <input type="hidden" name="step" value="{{ step }}">

  {% for level in levels %}
  <fieldset>
    <legend>Level {{ level }}: {{ objectives[level] }}</legend>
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
      Back
    </a>
    {% endif %}
    <button type="submit" class="button primary">Next</button>
  </div>
</form>
{% endblock %}
```

- [ ] **Step 4: Translate `_LEVEL_LABELS` and the invalid-answer validation error in `interview.py`**

In `samm_tool/webapp/interview.py`, apply this exact replacement:

```python
_LEVEL_LABELS = [
    (0.0, "Não"),
    (0.25, "Pouco"),
    (0.5, "Parcialmente"),
    (0.75, "Majoritariamente"),
    (1.0, "Sim"),
]
```
becomes:
```python
_LEVEL_LABELS = [
    (0.0, "No"),
    (0.25, "Slightly"),
    (0.5, "Partially"),
    (0.75, "Mostly"),
    (1.0, "Yes"),
]
```

And this exact replacement:

```python
                if value not in webapp_db.ALLOWED_VALUES:
                    error = "Selecione uma resposta válida para cada nível."
                    break
```
becomes:
```python
                if value not in webapp_db.ALLOWED_VALUES:
                    error = "Select a valid answer for each level."
                    break
```

- [ ] **Step 5: Run the questionnaire/result test file again to confirm it passes**

Run: `pytest tests/webapp/test_questionnaire_and_result.py -v`
Expected: all tests PASS.

- [ ] **Step 6: Commit**

```bash
git add samm_tool/webapp/templates/questionnaire.html samm_tool/webapp/interview.py tests/webapp/test_questionnaire_and_result.py
git commit -m "i18n: translate questionnaire screen and answer scale to English"
```

---

### Task 4: Result page (result.html)

**Files:**
- Modify: `samm_tool/webapp/templates/result.html`
- Test: none (no existing test asserts on this page's Portuguese copy — verify with the command in Step 2 below)

**Interfaces:**
- Consumes: nothing from other tasks.
- Produces: nothing later tasks depend on.

- [ ] **Step 1: Translate `result.html`**

Replace the full file content with:

```html
{% extends "base.html" %}
{% block title %}Result — {{ assessment['organization'] }}{% endblock %}
{% block content %}
<h1>Assessment result</h1>
<p>
  <strong>Organization:</strong> {{ assessment['organization'] }} ·
  <strong>Project:</strong> {{ assessment['project'] }} ·
  <strong>Interviewee:</strong> {{ assessment['interviewee'] }} ·
  <strong>Date:</strong> {{ assessment['assessment_date'] }}
</p>

<h2>Overall maturity: {{ "%.2f"|format(overall) }} / 3.00</h2>
<div class="radar">{{ radar_svg | safe }}</div>

<h2>Score by business function</h2>
<table>
  <thead><tr><th>Function</th><th>Score</th></tr></thead>
  <tbody>
    {% for f in business_functions %}
    <tr><td>{{ f }}</td><td>{{ "%.2f"|format(function_scores[f]) }}</td></tr>
    {% endfor %}
  </tbody>
</table>

<h2>Score by practice</h2>
<table>
  <thead><tr><th>Code</th><th>Practice</th><th>Score</th></tr></thead>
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

<h2>Improvement roadmap</h2>
{% if items %}
  {% for it in items %}
  <h3>{{ loop.index }}. {{ it.code }} · {{ it.practice }} — gap +{{ "%.2f"|format(it.gap) }}</h3>
  <p>Current {{ "%.2f"|format(it.current) }} → target {{ "%.2f"|format(it.target) }}</p>
  <ul>
    {% for a in it.actions %}
    <li>Stream {{ a.stream }} ({{ a.stream_name }}) → Level {{ a.next_level }}: {{ a.objective }}</li>
    {% endfor %}
  </ul>
  {% endfor %}
{% else %}
<p>All practices meet or exceed the target. 🎉</p>
{% endif %}

<p class="downloads">
  <a href="{{ url_for('interview.download', assessment_id=assessment['id'], kind='report.md') }}">
    Download report.md
  </a>
  ·
  <a href="{{ url_for('interview.download', assessment_id=assessment['id'], kind='radar.svg') }}">
    Download radar.svg
  </a>
</p>
{% endblock %}
```

- [ ] **Step 2: Run the questionnaire/result test file to confirm no regression**

Run: `pytest tests/webapp/test_questionnaire_and_result.py -v`
Expected: all tests PASS (these tests check score numbers, XSS escaping, and download content — none assert on the Portuguese copy being replaced, so this run must be clean with no test changes needed).

- [ ] **Step 3: Commit**

```bash
git add samm_tool/webapp/templates/result.html
git commit -m "i18n: translate assessment result page to English"
```

---

### Task 5: README user manual (`## Web interview app` section)

**Files:**
- Modify: `README.md` (lines 59-208 — everything in the `## Web interview app` section below its first two intro paragraphs, up to but not including `## Example`)

**Interfaces:**
- Consumes: nothing from other tasks.
- Produces: nothing later tasks depend on.

- [ ] **Step 1: Translate the README section**

In `README.md`, the `## Web interview app` section heading (line 51) and its first two paragraphs (lines 53-57, already English: "For live interviews, use the browser-based interface..." / "This is an additional way to use the toolkit...") stay unchanged. Replace everything from the `### Instalação e inicialização` heading (line 59) through the last bullet of the `### Segurança` subsection (line 208, ending in "...prevenindo XSS"), keeping the blank line that follows before `## Example`, with:

```markdown
### Installation and startup

```bash
pip install -e ".[web]"   # installs Flask (optional dependency)
samm-tool web              # starts at http://127.0.0.1:5000
```

`web` command options:

| Flag | Default | Description |
|---|---|---|
| `--host` | `127.0.0.1` | network address the server listens on |
| `--port` | `5000` | TCP port |
| `--debug` | disabled | enables Flask debug mode (auto-reload, detailed tracebacks) |

### 1. Create an account (Sign up)

Go to `http://127.0.0.1:5000` (redirects to `/login` if you're not logged
in) and click **Sign up**. Fill in:

- **Name** — your name
- **Role** — your role (e.g., AppSec Analyst)
- **Organization** — the company/team **you** belong to (not the
  organization being assessed — that's asked later, per assessment)
- **Email** — used as the login; must be unique
- **Password** — at least 8 characters, no other complexity rules

On signup, you're logged in automatically and taken straight to the
dashboard (**My assessments**). An already-registered email produces an
error message and the form is re-shown without creating the account.

### 2. Log in / Log out

- **Log in** (`/login`): email and password.
- **Log out**: the **Log out** button in the top-right corner, available on
  any page while you're logged in.

The session uses a Flask-signed cookie (key generated once and persisted to
`instance/secret_key`); it doesn't expire automatically beyond the browser's
default behavior.

### 3. Dashboard ("My assessments")

The home screen (`/`) shows:

- An **Assessment in progress** card, with a **Continue** button, if you
  have an assessment that isn't finished yet.
- The **New assessment** button, to start a new interview.
- The list of **Completed assessments**, each linking to its result page.

> **Note:** the dashboard only shows the most recent in-progress assessment.
> If you click "New assessment" while one is already in progress, the
> earlier one stays saved in the database but stops appearing on the
> dashboard — finish an interview before starting another to avoid losing
> access to it through the interface.

### 4. Start a new assessment

On **New assessment** (`/assessments/new`), fill in the interview details:

- **Organization** — the organization/company being assessed
- **Project** — the project or product in scope
- **Interviewee** — the name of the person being interviewed
- **Date** — the interview date

On confirming (**Start interview**), the assessment is created with
"in progress" status and you're taken straight to the first question of the
questionnaire.

### 5. Answer the questionnaire

The questionnaire covers the **15 SAMM practices**, each with **2 streams (A
and B)** — 30 screens in total, always in the same order (practice × stream,
never shuffled). Each screen shows:

- The practice's code and name (e.g., `SM · Strategy & Metrics`) and the
  current stream, with the question number at the top ("Question X of 30")
- The practice/stream's **3 maturity levels**, each with its objective
  described
- For each level, a choice among 5 answers:

| Answer | Numeric value |
|---|---|
| No | 0.0 |
| Slightly | 0.25 |
| Partially | 0.5 |
| Mostly | 0.75 |
| Yes | 1.0 |

Navigation:

- **Next** saves the current screen's 3 answers and advances to the next
  one. All 3 answers are required — the screen won't advance without them.
- **Back** (available from the 2nd question onward) returns to the previous
  screen without losing what's already been answered; answers already saved
  appear pre-selected when revisiting a screen.

Each answer is written to the database as soon as you click **Next** —
there's no separate "save" button, and no risk of losing answers already
given. If you close the browser mid-interview, you can come back later, log
in again, and click **Continue** on the dashboard: you resume exactly at the
next unanswered question.

After answering the last of the 30 screens, the assessment is automatically
marked as completed and you're redirected to the result page.

### 6. Result page

Once completed, the assessment always shows (`/assessments/<id>/result`):

- **Overall maturity** — average of the 15 practices, on a 0–3 scale
- The **maturity radar** (SVG), with the current score overlaid on the
  default target (level 2.0 across all practices — the same default used by
  `samm-tool roadmap`/`report` without `--target`)
- A **score by business function** table (Governance, Design,
  Implementation, Verification, Operations)
- A **score by practice** table (the 15 practices, each 0–3)
- **Improvement roadmap** — a list prioritized by the largest gap to the
  target, with concrete actions (the level to reach in each stream) to close
  each gap; if all practices already meet the target, that's stated
  explicitly instead of showing an empty list
- Links to download **report.md** and **radar.svg**, generated by the same
  modules used by the CLI's `samm-tool report` flow

Completed assessments are read-only — there's no way to edit answers through
the interface once they're completed.

### Where the data lives

Everything lives under `instance/`, created in the folder you ran
`samm-tool web` from (git-ignored — never versioned):

- `instance/samm.db` — SQLite database with users, assessments, and answers
- `instance/secret_key` — key used to sign session cookies (generated once,
  with permissions restricted to the file's owner)
- `instance/reports/<id>/report.md` and `radar.svg` — generated the first
  time each assessment's result page is opened, and reused by the download
  links

### Security

- Passwords hashed with PBKDF2 (`werkzeug.security`), never stored in plain
  text
- CSRF protection on every form that changes data (signup, login, logout,
  new assessment, questionnaire)
- Each assessment is only accessible to the user who created it — any
  attempt to access another user's assessment returns 404
- Free-text user input (name, role, organization, project, interviewee) is
  never rendered as raw HTML — always auto-escaped by Jinja2, preventing XSS
```

- [ ] **Step 2: Verify no Portuguese remains in the README**

Run: `grep -n -P '[^\x00-\x7F]' README.md`
Expected: no output (the file contains no non-ASCII characters at all — no accented words remain anywhere in the file, not just in the translated section).

- [ ] **Step 3: Commit**

```bash
git add README.md
git commit -m "docs: translate web interview app manual to English"
```

---

### Task 6: Full-suite verification sweep

**Files:** none modified — this task only runs verification commands across the whole repo.

**Interfaces:**
- Consumes: the completed translations from Tasks 1-5.
- Produces: final confirmation the branch is ready for the whole-branch review.

- [ ] **Step 1: Run the full test suite**

Run: `pytest`
Expected: all tests PASS, zero failures.

- [ ] **Step 2: Grep the in-scope files for any remaining Portuguese**

Run:
```bash
grep -rn -P '[^\x00-\x7F]' samm_tool/webapp/templates samm_tool/webapp/auth.py samm_tool/webapp/interview.py README.md
```
Expected: the only matches remaining are the middle-dot `·` separator, the em dash `—`, and the 🎉 emoji (all listed as non-translatable punctuation in the plan's Global Constraints) — no actual Portuguese words. If any Portuguese word appears, translate it following the same style as the task that owns that file, then re-run this command and Step 1 until both are clean.

- [ ] **Step 3: Confirm no commit is needed**

This task makes no file changes when Steps 1-2 are already clean; it exists purely as a gate. If Step 2 required a fix, commit that fix with a message describing what was missed, e.g.:

```bash
git add <fixed files>
git commit -m "i18n: fix remaining Portuguese string missed in earlier translation pass"
```
