# owasp-samm-toolkit

> A lightweight **OWASP SAMM v2** toolkit: run a maturity assessment, compute
> scores per practice and business function, generate a prioritised improvement
> **roadmap**, and render a Markdown **report** with an SVG maturity radar.

[![CI](https://github.com/kbcasurf/owasp-samm-toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/kbcasurf/owasp-samm-toolkit/actions/workflows/ci.yml)

---

## What this demonstrates

Running an AppSec program the way a **SAMM assessment** actually works — not just
operating scanners, but **measuring maturity, setting targets, and producing an
actionable roadmap**. It models the full SAMM v2 structure:

- **5 business functions** → **15 security practices** → **2 streams each** → **3 maturity levels**
- Answers are fractions per practice/stream/level (`0 / 0.25 / 0.5 / 0.75 / 1.0`)
- Scores roll up: stream → practice → business function → overall (all on a 0–3 scale)
- A **target profile** drives gap analysis and a ranked roadmap

No heavy dependencies — pure Python + PyYAML. The radar chart is generated as
hand-built **SVG** (no matplotlib), so output embeds cleanly on GitHub.

## Install

Requires **Python 3.9+**.

```bash
pip install -e .        # exposes the `samm-tool` command
# or run without installing:
python -m samm_tool --help
```

## Usage

```bash
# 1. Create a blank assessment (+ a target profile)
samm-tool init -o assessment.yaml --target target.yaml --target-level 2.0

# 2. Fill in assessment.yaml, then see the scores
samm-tool score assessment.yaml

# 3. Get a prioritised improvement roadmap
samm-tool roadmap assessment.yaml --target target.yaml

# 4. Generate a Markdown report + SVG radar
samm-tool report assessment.yaml --target target.yaml --outdir reports
```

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

## Example

A worked, fictional assessment lives in [`examples/`](examples/); the generated
output is committed in [`reports/`](reports/):

- 📊 [`reports/report.md`](reports/report.md) — full report
- 🕸️ [`reports/radar.svg`](reports/radar.svg) — maturity radar (current vs target)

Regenerate it with:

```bash
samm-tool report examples/example-assessment.yaml \
  --target examples/target-profile.yaml --outdir reports
```

## Assessment format

```yaml
meta:
  organization: Acme FinTech
  assessor: Jane Doe
  date: 2026-07-20
answers:
  SM: {A: {1: 1.0, 2: 0.25, 3: 0.0}, B: {1: 0.5, 2: 0.25, 3: 0.0}}
  # ... all 15 practice codes (SM PC EG TA SR SA SB SD DM AA RT ST IM EM OM)
```

## Target profile format

The `roadmap` and `report` commands take an optional `--target` profile: a
per-practice maturity goal on the 0–3 scale. Generate one with
`init --target`, or hand-write it — any practice you omit falls back to
`--target-level` (default `2.0`).

```yaml
targets:
  SM: 2.0
  SB: 3.0   # aim higher where the team is strong
  EG: 1.5   # pragmatic floor for lower-priority practices
  # ... any of the 15 practice codes; omitted ones use --target-level
```

## Scoring model

| Level | Formula | Range |
|---|---|---|
| Stream | sum of its 3 level fractions | 0.0–3.0 |
| Practice | mean of streams A and B | 0.0–3.0 |
| Business function | mean of its 3 practices | 0.0–3.0 |
| Overall | mean of all 15 practices | 0.0–3.0 |

## Development

```bash
pip install -e ".[dev]"
pytest -q
ruff check .
```

## Attribution

The SAMM model text is summarised from the **OWASP SAMM v2** project
(CC BY-SA 4.0). See [`NOTICE`](NOTICE). This toolkit's code is MIT-licensed
(see [`LICENSE`](LICENSE)) and is an independent, unofficial helper — not an
official OWASP release.
