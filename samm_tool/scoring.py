"""SAMM scoring.

An assessment answers, for every practice/stream/level, "to what extent is this
achieved?" as a fraction in [0, 1] (0 = No, 0.25/0.5/0.75 = Partially, 1 = Yes).

Scoring model (mirrors the SAMM v2 scorecard):
  * stream score   = sum of its 3 level fractions            -> [0.0, 3.0]
  * practice score = mean of its two streams (A, B)          -> [0.0, 3.0]
  * function score = mean of its 3 practice scores           -> [0.0, 3.0]
  * overall score  = mean of all 15 practice scores          -> [0.0, 3.0]
"""

from . import model


def stream_score(answers, code, stream):
    """Sum the three level fractions for one stream -> [0, 3]."""
    return sum(float(answers[code][stream][level]) for level in model.LEVELS)


def practice_score(answers, code):
    """Mean of the two stream scores -> [0, 3]."""
    return sum(stream_score(answers, code, s) for s in model.STREAMS) / len(model.STREAMS)


def function_score(answers, function):
    """Mean practice score for a business function -> [0, 3]."""
    codes = model.practices_in(function)
    return sum(practice_score(answers, c) for c in codes) / len(codes)


def overall_score(answers):
    """Mean of all 15 practice scores -> [0, 3]."""
    codes = model.practice_codes()
    return sum(practice_score(answers, c) for c in codes) / len(codes)


def practice_scores(answers):
    """{code: score} for all practices."""
    return {c: practice_score(answers, c) for c in model.practice_codes()}


def function_scores(answers):
    """{function: score} for all business functions."""
    return {f: function_score(answers, f) for f in model.BUSINESS_FUNCTIONS}
