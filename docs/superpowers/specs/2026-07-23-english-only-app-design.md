# English-only app — design spec

Date: 2026-07-23

## Problem

The web interview app is currently a hardcoded mix of two languages: the UI
chrome (templates, flash messages, validation errors) is 100% Portuguese,
while the SAMM model content (`samm_tool/model.py`) and the CLI report
generator (`samm_tool/report.py`) are 100% English. There is no language
switching mechanism today — it's a fixed, inconsistent blend. An English-
speaking user sees questionnaire objectives in English but every button,
label, and error message in Portuguese.

We considered building real pt/en internationalization (Accept-Language
detection, translation catalogs) but decided against it: the official OWASP
SAMM community translation project (`owaspsamm/i18n-pt-BR` on GitHub, managed
via CrowdIn) only has the 5 business-function names/descriptions and the 3
generic maturity-level descriptions translated — the practice names, stream
names, and per-level objectives that this app actually needs are untranslated
stub files in that project. Rather than inventing unofficial terminology for
content the community hasn't translated yet, we're converging the whole app
on a single language: English, which is already the source language of the
SAMM model content and the CLI report.

## Goals

- English is the single, standard language across the entire application:
  web UI templates, flash/validation messages, the CLI Markdown report, and
  the `README.md` user manual. No language selector, no per-user or
  per-server language configuration.
- After this change, `samm_tool/model.py`, `samm_tool/report.py`, and
  `samm_tool/cli.py` need no changes — they're already English and already
  match official OWASP SAMM terminology (verified against the source model
  content in the OWASP SAMM GitHub organization).
- Existing tests that assert on Portuguese strings are updated to assert the
  new English strings instead.

## Non-goals

- Any language-switching mechanism (locale detection, `--lang` flag,
  translation catalogs). This spec is a one-way content translation, not an
  i18n system.
- Translating `docs/superpowers/specs/2026-07-22-web-interview-app-design.md`
  or `docs/superpowers/plans/2026-07-22-web-interview-app.md`. These are
  historical process artifacts, not app content, and are left as-is.
- Changing `"Invalid CSRF token"` / `"Invalid step"` in
  `samm_tool/webapp/auth.py` / `interview.py` — these are raw protocol-error
  responses for malformed/tampered requests (not normal user flow), already
  in English, and out of scope.
- Any behavioral, structural, or architectural change. This is a text-only
  change: no routes, templates structure, schema, or logic change — only the
  strings rendered to the user.

## Scope — files to translate (Portuguese → English)

**Templates** (`samm_tool/webapp/templates/`):
- `base.html` — nav labels ("Minhas avaliações", "Sair"), and the
  `<html lang="pt-br">` attribute → `<html lang="en">`.
- `dashboard.html`, `login.html`, `register.html`, `new_assessment.html`,
  `questionnaire.html`, `result.html` — all visible copy: headings, form
  labels, button text, empty-state messages.

**Python** (`samm_tool/webapp/`):
- `auth.py` — the invalid-credentials flash message and registration
  validation error strings.
- `interview.py` — `_LEVEL_LABELS` (Não/Pouco/Parcialmente/Majoritariamente/
  Sim → the English SAMM answer-scale equivalents) and the two validation
  error strings (invalid answer selection, missing required fields on new
  assessment).

**Docs:**
- `README.md` — the `## Web interview app` section (the user manual added in
  the most recent commit), currently 100% Portuguese, translated to English
  to match the rest of the file.

**Tests** (updated to match, not translated as content — these are
assertions, so they must track whatever the new English copy actually says):
- `tests/webapp/test_dashboard.py:13`
- `tests/webapp/test_questionnaire_and_result.py:23`
- Any other test asserting on now-changed Portuguese strings, found by
  grepping the test suite for the translated phrases during implementation.

## Content approach

Translating Portuguese UI copy into English is lower-risk than the reverse:
there's no external terminology to source, since English is already the
model's home language. The app's 5-point answer scale (0 / 0.25 / 0.5 / 0.75
/ 1.0) is bespoke to this tool — it doesn't match OWASP SAMM's own official
answer sets (a differently-scoped, 4-point "coverage across applications"
scale), so there's no official English wording to adopt. `_LEVEL_LABELS` in
`interview.py` becomes:

| Value | Current (pt) | New (en) |
|---|---|---|
| 0.0 | Não | No |
| 0.25 | Pouco | Slightly |
| 0.5 | Parcialmente | Partially |
| 0.75 | Majoritariamente | Mostly |
| 1.0 | Sim | Yes |

## Testing

After translating, run the existing test suite (`pytest`) — failures will
point directly at any remaining Portuguese-string assertions that need
updating. No new tests are needed since this is a content-only change; the
existing coverage (auth, dashboard, questionnaire/result flows) already
exercises every page being translated.
