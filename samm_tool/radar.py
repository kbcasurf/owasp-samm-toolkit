"""Dependency-free SVG radar chart of the 5 business-function scores.

Renders current scores (and, optionally, a target overlay) on a pentagon with a
0-3 radial scale. Pure Python string building — no matplotlib, so the toolkit
stays light and the output embeds cleanly in Markdown/HTML on GitHub.
"""

import math

from . import model

_SIZE = 420
_CENTER = _SIZE / 2
_RADIUS = 150
_MAX = 3.0


def _point(index, count, value):
    """Cartesian point for axis `index` at radial `value` (0.._MAX)."""
    angle = -math.pi / 2 + (2 * math.pi * index / count)
    r = _RADIUS * (value / _MAX)
    return (_CENTER + r * math.cos(angle), _CENTER + r * math.sin(angle))


def _polygon(values, count):
    pts = [_point(i, count, v) for i, v in enumerate(values)]
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)


def render(function_scores, targets=None):
    """Return an SVG string. `function_scores` is {function: score}."""
    funcs = model.BUSINESS_FUNCTIONS
    count = len(funcs)
    values = [function_scores[f] for f in funcs]

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{_SIZE}" height="{_SIZE}" '
        f'viewBox="0 0 {_SIZE} {_SIZE}" font-family="sans-serif" font-size="12">',
        f'<rect width="{_SIZE}" height="{_SIZE}" fill="white"/>',
    ]

    # Concentric grid rings at 1, 2, 3.
    for ring in (1, 2, 3):
        grid = _polygon([ring] * count, count)
        parts.append(
            f'<polygon points="{grid}" fill="none" stroke="#d0d7de" stroke-width="1"/>'
        )

    # Axes + labels.
    for i, name in enumerate(funcs):
        x, y = _point(i, count, _MAX)
        parts.append(
            f'<line x1="{_CENTER}" y1="{_CENTER}" x2="{x:.1f}" y2="{y:.1f}" '
            f'stroke="#d0d7de" stroke-width="1"/>'
        )
        lx, ly = _point(i, count, _MAX + 0.45)
        anchor = "middle"
        if lx < _CENTER - 5:
            anchor = "end"
        elif lx > _CENTER + 5:
            anchor = "start"
        parts.append(
            f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="{anchor}" '
            f'fill="#24292f">{name}</text>'
        )

    # Optional target overlay (dashed).
    if targets is not None:
        tvals = [targets[f] for f in funcs]
        parts.append(
            f'<polygon points="{_polygon(tvals, count)}" fill="none" '
            f'stroke="#fb8500" stroke-width="2" stroke-dasharray="6 4"/>'
        )

    # Current scores (filled).
    parts.append(
        f'<polygon points="{_polygon(values, count)}" fill="#0a66c2" '
        f'fill-opacity="0.25" stroke="#0a66c2" stroke-width="2"/>'
    )

    # Score labels at each vertex.
    for i, v in enumerate(values):
        x, y = _point(i, count, v)
        parts.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="#0a66c2"/>'
        )

    parts.append("</svg>")
    return "\n".join(parts)
