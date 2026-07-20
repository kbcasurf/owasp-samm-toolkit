"""Gap analysis and improvement roadmap.

Compares current practice scores against a target profile and produces a
prioritised list of improvement actions (largest gaps first). For each practice
below target, it points to the next maturity level's objective per stream.
"""

import math

import yaml

from . import model, scoring


def load_target(path, default=2.0):
    """Load a target profile YAML ({code: target}). Missing entries default."""
    with open(path, encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    targets = data.get("targets", data)
    return {c: float(targets.get(c, default)) for c in model.practice_codes()}


def uniform_target(value=2.0):
    """A flat target profile: the same maturity target for every practice."""
    return {c: float(value) for c in model.practice_codes()}


def _next_level(current_stream_score):
    """The next maturity level to pursue given a stream score in [0, 3]."""
    return min(3, math.floor(current_stream_score) + 1)


def build(answers, targets):
    """Return roadmap items ordered by gap (desc), then practice order."""
    items = []
    order = {c: i for i, c in enumerate(model.practice_codes())}
    for code in model.practice_codes():
        current = scoring.practice_score(answers, code)
        target = targets[code]
        gap = round(target - current, 3)
        if gap <= 0:
            continue
        actions = []
        for stream in model.STREAMS:
            s_score = scoring.stream_score(answers, code, stream)
            if s_score >= target:
                continue
            nxt = _next_level(s_score)
            actions.append({
                "stream": stream,
                "stream_name": model.stream_name(code, stream),
                "next_level": nxt,
                "objective": model.level_objective(code, stream, nxt),
            })
        items.append({
            "code": code,
            "practice": model.practice_name(code),
            "function": model.business_function(code),
            "current": round(current, 2),
            "target": round(target, 2),
            "gap": gap,
            "actions": actions,
        })
    items.sort(key=lambda it: (-it["gap"], order[it["code"]]))
    return items
