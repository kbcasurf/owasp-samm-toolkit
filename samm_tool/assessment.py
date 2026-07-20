"""Load, validate and build SAMM assessment answer sets."""

import yaml

from . import model

ALLOWED = {0.0, 0.25, 0.5, 0.75, 1.0}


def blank_answers():
    """A fully-zeroed answer set covering every practice/stream/level."""
    return {
        code: {s: {lvl: 0.0 for lvl in model.LEVELS} for s in model.STREAMS}
        for code in model.practice_codes()
    }


def template_dict():
    """A human-friendly blank assessment ready to serialise to YAML."""
    return {
        "meta": {"organization": "", "assessor": "", "date": ""},
        "answers": blank_answers(),
    }


def _validate(answers):
    """Raise ValueError if the answer set is malformed or out of range."""
    for code in model.practice_codes():
        if code not in answers:
            raise ValueError(f"missing practice '{code}' in assessment")
        for stream in model.STREAMS:
            if stream not in answers[code]:
                raise ValueError(f"missing stream '{stream}' for practice '{code}'")
            for level in model.LEVELS:
                if level not in answers[code][stream]:
                    raise ValueError(f"missing level {level} for {code}/{stream}")
                value = float(answers[code][stream][level])
                if value not in ALLOWED:
                    raise ValueError(
                        f"{code}/{stream}/L{level} = {value}; "
                        f"allowed values are {sorted(ALLOWED)}"
                    )
    return answers


def load(path):
    """Load an assessment YAML file. Returns (meta, answers)."""
    with open(path, encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    meta = data.get("meta", {})
    answers = data.get("answers")
    if answers is None:
        raise ValueError("assessment file has no 'answers' section")
    # YAML loads level keys as ints already; normalise just in case.
    normalised = {
        code: {
            s: {int(lvl): float(v) for lvl, v in answers[code][s].items()}
            for s in answers[code]
        }
        for code in answers
    }
    return meta, _validate(normalised)
