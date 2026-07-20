import os

import pytest

from samm_tool import assessment, model, radar, report, roadmap, scoring

EXAMPLE = os.path.join("examples", "example-assessment.yaml")
TARGET = os.path.join("examples", "target-profile.yaml")


def test_model_shape():
    assert len(model.practice_codes()) == 15
    for f in model.BUSINESS_FUNCTIONS:
        assert len(model.practices_in(f)) == 3


def test_blank_answers_score_zero():
    answers = assessment.blank_answers()
    assert scoring.overall_score(answers) == 0.0


def test_full_answers_score_three():
    answers = {
        c: {s: {lvl: 1.0 for lvl in model.LEVELS} for s in model.STREAMS}
        for c in model.practice_codes()
    }
    assert scoring.overall_score(answers) == pytest.approx(3.0)
    assert scoring.practice_score(answers, "SB") == pytest.approx(3.0)


def test_stream_and_practice_scoring():
    answers = assessment.blank_answers()
    answers["SB"]["A"] = {1: 1.0, 2: 1.0, 3: 0.5}  # stream A = 2.5
    answers["SB"]["B"] = {1: 1.0, 2: 0.5, 3: 0.0}  # stream B = 1.5
    assert scoring.stream_score(answers, "SB", "A") == pytest.approx(2.5)
    assert scoring.practice_score(answers, "SB") == pytest.approx(2.0)


def test_validation_rejects_bad_value():
    _meta, answers = assessment.load(EXAMPLE)
    answers["SB"]["A"][1] = 0.9  # not in the allowed set
    with pytest.raises(ValueError):
        assessment._validate(answers)


def test_load_example():
    meta, answers = assessment.load(EXAMPLE)
    assert meta["organization"].startswith("Acme")
    assert 0.0 < scoring.overall_score(answers) < 3.0


def test_roadmap_orders_by_gap_and_skips_met_targets():
    _meta, answers = assessment.load(EXAMPLE)
    targets = roadmap.load_target(TARGET)
    items = roadmap.build(answers, targets)
    assert items, "expected some practices below target"
    gaps = [it["gap"] for it in items]
    assert gaps == sorted(gaps, reverse=True)
    # A practice already at/above target must not appear.
    for it in items:
        assert it["gap"] > 0


def test_roadmap_next_level_actions():
    answers = assessment.blank_answers()
    answers["TA"]["A"] = {1: 1.0, 2: 0.0, 3: 0.0}  # stream A at level 1
    targets = roadmap.uniform_target(2.0)
    items = {it["code"]: it for it in roadmap.build(answers, targets)}
    ta = items["TA"]
    stream_a = next(a for a in ta["actions"] if a["stream"] == "A")
    assert stream_a["next_level"] == 2


def test_report_and_radar_render():
    meta, answers = assessment.load(EXAMPLE)
    targets = roadmap.load_target(TARGET)
    md = report.render_markdown(meta, answers, targets)
    assert "Improvement roadmap" in md
    assert "Overall maturity" in md
    svg = radar.render(scoring.function_scores(answers))
    assert svg.startswith("<svg") and svg.rstrip().endswith("</svg>")
